using System;
using System.Globalization;
using System.Linq;

// The game looks for components by the name of their class, which is also the name of the element in Items.xml.
namespace Barotrauma.Items.Components;

/// <summary>Holds the tablets, and uses one up when it stops an infection.</summary>
public class BallastAutoInjector : ItemComponent
{
    private const float DosesPerTube = 5;
    // Signals arrive on every update, so if there hasn't been a 0 for a while, the wire is gone.
    private const double SignalMemory = 0.5;

    private double turnedOffUntil;

    public BallastAutoInjector(Item item, ContentXElement element) : base(item, element)
    {
        // Otherwise, it wouldn't update.
        IsActive = true;
    }

    /// <summary>On, unless a wire is telling it not to be. That way, a unit without wires always protects the tank.</summary>
    public bool IsOn => Timing.TotalTime >= turnedOffUntil;

    private Item Loaded => item.OwnInventory?.AllItems.FirstOrDefault(i => i.Condition > 0);

    /// <summary>Whether it's on a wall in this room. One that somebody is carrying doesn't count.</summary>
    public bool Protects(Hull hull) =>
        item.CurrentHull == hull && item.ParentInventory == null && item.GetComponent<Holdable>() is { Attached: true };

    /// <summary>Uses a tablet, or all of a jar of chlorine.</summary>
    /// <returns>Whether there was anything to use.</returns>
    public bool TryDose()
    {
        if (!IsOn || Loaded is not { } loaded) { return false; }
        float dose = loaded.HasTag("ballastfloricide".ToIdentifier()) ? loaded.MaxCondition / DosesPerTube : loaded.MaxCondition;
        float left = loaded.Condition - dose;
        // Don't leave a crumb behind because of rounding.
        loaded.Condition = left < loaded.MaxCondition * 0.01f ? 0 : left;
        return true;
    }

    public override void Update(float deltaTime, Camera cam)
    {
        base.Update(deltaTime, cam);
        // The game's own output for this stays blank until there has been something inside, and a blank isn't a 0.
        int percentage = (int)MathF.Round(Loaded?.ConditionPercentage ?? 0);
        item.SendSignal(percentage.ToString(CultureInfo.InvariantCulture), "percentage_left");
    }

    public override void ReceiveSignal(Signal signal, Connection connection)
    {
        // Doesn't call the original, because that would stop it from updating.
        if (connection.Name != "set_active") { return; }
        turnedOffUntil = signal.value == "0" ? Timing.TotalTime + SignalMemory : 0;
    }
}
