using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Barotrauma;
using Barotrauma.Items.Components;
using HarmonyLib;
using Microsoft.Xna.Framework;

namespace BallastFloricide;

// Every infection starts here, whether it's from spores or from the "ballastflora infect" command.
[HarmonyPatch(typeof(Pump), nameof(Pump.InfectBallast))]
public static class StopInfection
{
    public static bool Prefix(Pump __instance, bool allowMultiplePerShip)
    {
        // The server decides, and clients see what's left.
        if (GameMain.NetworkMember is { IsClient: true }) { return true; }
        Hull hull = __instance.Item.CurrentHull;
        if (hull == null) { return true; }
        string sub = hull.Submarine?.Info?.Name ?? "a sub";
        // The game won't infect a sub twice, so don't waste a dose on it.
        if (hull.BallastFlora != null ||
            (!allowMultiplePerShip && Hull.HullList.Any(h => h.Submarine == hull.Submarine && h.BallastFlora != null)))
        {
            Plugin.Log($"Spores reached a pump on {sub}, but there's already ballast flora. No doses used.");
            return true;
        }

        // The units don't know about each other, so all of them release a dose.
        int doses = Item.ItemList.Select(i => i.GetComponent<BallastAutoInjector>())
            .Where(unit => unit != null && unit.Protects(hull)).ToList()
            .Count(unit => unit.TryDose());
        if (doses == 0)
        {
            Plugin.Log($"An infection got through on {sub}. That tank has no working Ballast Auto-Injector.");
            return true;
        }
        Plugin.Log($"Stopped an infection on {sub} with {doses} {(doses == 1 ? "dose" : "doses")}.");
        return false;
    }
}

// The game doesn't have a setting for this.
[HarmonyPatch]
public static class OnlyInBallast
{
    public static MethodBase TargetMethod() =>
        AccessTools.GetDeclaredMethods(typeof(Holdable)).First(m => m.Name == nameof(Holdable.CanBeAttached) && m.GetParameters().Length == 3);

    public static void Postfix(Holdable __instance, Character user, bool showMessage, ref bool __result)
    {
        if (!__result || __instance.Item.Prefab.Identifier != Plugin.Injector) { return; }
        Hull hull = __instance.Item.CurrentHull ?? user?.CurrentHull;
        if (hull != null && IsBallast(hull)) { return; }
        __result = false;
#if !SERVER
        if (showMessage && user != null && user == Character.Controlled)
        {
            GUI.AddMessage(TextManager.Get("ballastautoinjector.wrongroom"), Color.Red);
        }
#endif
    }

    // Spores pick from the pumps with this tag, or from all of them if none have it.
    private static bool IsBallast(Hull hull)
    {
        Identifier ballast = "ballast".ToIdentifier();
        List<Item> pumps = Powered.PoweredList.OfType<Pump>().Select(p => p.Item).Where(i => i.Submarine == hull.Submarine).ToList();
        bool anyTagged = pumps.Any(p => p.HasTag(ballast));
        return pumps.Any(p => p.CurrentHull == hull && (!anyTagged || p.HasTag(ballast)));
    }
}

// If they'd had any, it wouldn't have become a Thalamus. The game does the same for things that explode in water.
[HarmonyPatch(typeof(AutoItemPlacer), "CreateItems")]
public static class NoneOnThalamusWrecks
{
    public static bool Prefix(ItemPrefab itemPrefab, KeyValuePair<ItemContainer, PreferredContainer> validContainer, ref List<Item> __result)
    {
        if (itemPrefab.Identifier != Plugin.Tablets && itemPrefab.Identifier != Plugin.Injector) { return true; }
        if (validContainer.Key.Item.Submarine?.WreckAI == null) { return true; }
        __result = new List<Item>();
        return false;
    }
}
