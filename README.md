# Quick Start Platoon

A World of Tanks mod for platoon leaders: ready up and start the battle with the main Battle button.

![Quick Start Platoon](Quick_start_platoon_cover.png)

## How it works

| Situation | The big button |
| --- | --- |
| You are not ready and someone else is not either | Only sets you ready |
| You are not ready and everyone else is | Sets you ready and starts the battle |
| You are ready | Works as usual. If someone is not ready, it asks before starting |
| You are ready and hold Ctrl | Sets you not ready |

It never starts a battle by itself when a platoon mate gets ready. After you click, it checks again that the platoon is the same and everyone is still ready just before starting. If anything has changed, it cancels and you click again. The text follows the game language.

Inspired by purtzel_hd's Platoon Quick Start. This is a separate mod with its own code. Do not install both at once.

## Install

1. Close the game.
2. Copy the file in [`release/`](release) into `World_of_Tanks/mods/<game version>/`. Made for 2.4.2.2.
3. Remove any older version of this mod.

## Build

- `python2.7 build.py` creates the `.wotmod`. It must be Python 2.7, the version the game uses.
- `python2.7 test.py` runs the tests in a simulated client. It needs a clone of [IzeBerg/wot-src](https://github.com/IzeBerg/wot-src) as `eu`, in `../src` or in the folder set in `WOT_REF`.

The code comments are in Spanish.

## License

[MIT](LICENSE). Not affiliated with Wargaming.
