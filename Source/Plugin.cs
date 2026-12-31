using Barotrauma;
using Barotrauma.Items.Components;
using Barotrauma.Plugins;
using HarmonyLib;

namespace BallastFloricide;

public sealed class Plugin : IBarotraumaPlugin
{
    private static readonly IDebugConsole DebugConsole = PluginServiceProvider.GetService<IDebugConsole>();
    private static readonly IHarmonyProvider HarmonyProvider = PluginServiceProvider.GetService<IHarmonyProvider>();
    private static readonly IItemComponentRegistrar Components = PluginServiceProvider.GetService<IItemComponentRegistrar>();

    internal const string Injector = "ballastautoinjector", Tablets = "ballastfloricide";

    public void Init()
    {
        Components.RegisterItemComponent<BallastAutoInjector>();
        HarmonyProvider.PatchAll();
        Log("Loaded.");
    }

    // The game puts the name of the mod in front of it.
    internal static void Log(string message) => DebugConsole.NewMessage(message);

    public void OnContentLoaded() { }

    // The game removes this plugin's Harmony patches by itself when it unloads.
    public void Dispose() { }
}
