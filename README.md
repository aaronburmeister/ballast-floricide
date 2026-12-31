# Ballast Floricide - Flora Prevention

A Barotrauma mod that lets you stop ballast flora before it takes root. Mount a Ballast Auto-Injector in each ballast tank and keep it stocked.

![Two tanks: one with two Ballast Auto-Injectors that take turns, and one with a single one](Docs/overview.png)

- **Ballast Floricide:** a tube of five copper and chlorine tablets. Each one stops one infection.
- **Chlorine:** works in a pinch, but a jar only stops one infection.
- **Wiring:** the device sends the percentage left and can be switched on and off. Several Ballast Auto-Injectors in one tank all dose at once, unless you wire them to take turns.
- It only prevents. Flora that has already taken root still has to be destroyed the usual way.

You can craft both items from the start. Shops sell them after Cold Caverns, where flora starts to appear.

Made for Barotrauma v1.15.41.0. Multiplayer is supported, but untested. If something is off, please open an issue.

## How it works

The game calls `Pump.InfectBallast` when spores get into a pump. The mod checks for stocked devices in that tank first and, if there are any, uses up a dose from each and skips the infection.

- `Source/BallastAutoInjector.cs`: the device, its doses and its wiring
- `Source/Patches.cs`: stopping infections, mounting only in ballast tanks, and keeping both items off Thalamus wrecks
- `Items.xml`: recipes, prices and where the items are found

## Design decisions

Claude wrote the code and made the art. These are choices that CreLox made along the way, and why:

- **Prevent it, don't switch it off.** Flora stays a threat. You can keep it out, but it takes equipment, supplies and upkeep.
- **Tablet Recipe: Copper and Chlorine.** The first idea was antibiotics, but those are for bacteria. Chlorine is used to treat real ballast water, and copper keeps things from growing on real ships.
- **Plain chlorine as the stopgap.** It works when you have nothing else, but one jar only stops one infection.
- **Made in the regular fabricator, with 20 medical skill.** Flora is the engineer's problem, but engineers who skipped biology have a harder time figuring this out. It only makes crafting slower, and a new engineer can realistically reach 20 before leaving Cold Caverns.
- **Sold by the engineering and general merchants, not the medical one.** Same reason.
- **Not found or sold in Cold Caverns.** Flora doesn't grow there.
- **Never on Thalamus wrecks.** A crew that had tablets wouldn't have ended up as one.
- **Ballast Auto-Injectors don't know about each other.** Several Ballast Auto-Injectors in one tank all dose at once and waste tablets. Making them take turns is a reward for wiring them up.
- **One output, the percentage left.** Counting doses or detecting spores would add little that players can't wire up themselves.
- **No indicator light.** You can see what's inside.
- **The game's own chlorine jar.** A cleaner one was made and thrown out. The janky look is part of Barotrauma.
- **You can't eat the tablets.** You can't eat chlorine either.

## Wiring

### Show what's left

For one Ballast Auto-Injector, you need a Memory Component, a Concatenation Component and a Text Display.

1. Wire `percentage_left` to `signal_in1` of the Concatenation Component.
2. Set the Memory Component to `%` and wire it to `signal_in2`.
3. Wire the Concatenation Component to the display.

For several, show the average. This fits into a Circuit Box:

![Circuit Box with an Adder, a Divide, a Concatenation and two Memory Components](Docs/average-display.png)

Set the first Memory Component to the number of Ballast Auto-Injectors, and the second one to `%`.

A display keeps the last value it received, so it won't show 0% for a Ballast Auto-Injector that has been disconnected or removed.

### Take turns

![Signal Check Component between two Ballast Auto-Injectors](Docs/take-turns.png)

1. Wire `percentage_left` of the first Ballast Auto-Injector to `signal_in` of a Signal Check Component.
2. Set the Signal Check Component's output to `1`, its false output to `0` and its target signal to `0`.
3. Wire its `signal_out` to `set_state` of the second Ballast Auto-Injector.

The second one takes over when the first one is empty. A Ballast Auto-Injector is only off while it keeps receiving 0. Without a signal, it's on.

## In the console

The console (F3) says when an infection was stopped and how many doses that took, when one got through, and when spores were ignored because the submarine already has ballast flora. To try it out, use `enablecheats` and then `ballastflora infect`, which infects a random ballast tank.

## Build it

You need the .NET 8 SDK and the game. `./build.sh` builds the mod and puts it in the game's LocalMods folder. `./build.sh 1.0.1` changes the version first. If the game isn't in the default Steam folder, set `GAME_DIR`.

Or build the DLLs by hand:

```
cd Source
dotnet build -c Release -p:GameDir="<Barotrauma folder>"
dotnet build -c Release -p:GameDir="<Barotrauma folder>" -p:Server=true
```

The second one is the build for multiplayer servers. `PluginInfo.xml` lists the file names that the game expects for both DLLs.

## Art

The sprites are 3D models, made by the scripts in `Tools`. The chlorine jar inside the device is the game's own sprite, which the mod points to and doesn't include.

## Credits

Idea, direction and testing by CreLox. Code and art made with Claude.
