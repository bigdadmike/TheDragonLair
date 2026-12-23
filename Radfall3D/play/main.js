// main.js: Radfall 3D's own few lines. Everything else is table.js, which every 3D game of ours shares.
import { run } from "./table.js";

run({
  name: "radfall",                 // window.radfall: what the tests look at
  saves: "RADFALL3D_SAVES",        // the PC game's own setting for where saves go
  mail: "mtkinsac@gmail.com",      // where a fault report is sent
});
