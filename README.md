# Ballast Floricide - Flora Prevention

A Barotrauma mod that lets you stop ballast flora before it takes root. Mount a Ballast Auto-Injector in each ballast tank and keep it stocked.

- **Ballast Floricide:** a tube of five copper and chlorine tablets. Each one stops one infection.
- **Chlorine:** works in a pinch, but a jar only stops one infection.
- **Wiring:** the device sends the percentage left and can be switched with `set_active`. Several units in one tank all dose at once, unless you wire them to take turns.
- It only prevents. Flora that has already taken root still has to be destroyed the usual way.

You can craft both items from the start. Shops sell them after Cold Caverns, where flora starts to appear.

Made for Barotrauma v1.15.41.0.

## How it works

The game calls `Pump.InfectBallast` when spores get into a pump. The mod checks for stocked devices in that tank first and, if there are any, uses up a dose from each and skips the infection.

- `Source/BallastAutoInjector.cs`: the device, its doses and its wiring
- `Source/Patches.cs`: stopping infections, mounting only in ballast tanks, and keeping both items off Thalamus wrecks
- `Items.xml`: recipes, prices and where the items are found

## Take turns

1. Wire `percentage_left` of unit A to a Signal Check Component.
2. Set it to send 1 when it receives 0, and 0 otherwise.
3. Wire its output to `set_active` of unit B.

A unit is only off while it keeps receiving 0. Without a signal, it's on.

## Build it

You need the .NET 8 SDK and the game. `./build.sh` builds the mod and puts it in the game's LocalMods folder. `./build.sh 0.2.0` changes the version first. If the game isn't in the default Steam folder, set `GAME_DIR`.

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
