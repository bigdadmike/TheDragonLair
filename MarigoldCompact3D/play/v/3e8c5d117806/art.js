// art.js: a picture by the game's own name for it. The list says which file is live (a painted final, or its stand-in); a name with no file is a plain pawn or a dark page.
let live = {};
export async function load() { try { live = await (await fetch("art/now.json")).json(); } catch (e) { console.error("art/now.json", e); } }
export const standee = (pic) => live["standee_" + String(pic || "").replace(/_/g, "-")] || "";
export const scene = (id) => live["scene_" + id] || "";
export const film = (file) => live["film_" + file] || "";
export const dark = "data:image/gif;base64,R0lGODlhAQABAIAAABYcJgAAACwAAAAAAQABAAACAkQBADs=";
