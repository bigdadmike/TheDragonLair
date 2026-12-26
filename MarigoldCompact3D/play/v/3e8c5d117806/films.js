// films.js: five cut scenes and the opening. Each has a file slot; with no file there the inked story cards below run in its place.
// Words: Clock's scripts with Shakespeare's changes of Dec 21 (span, not jump; no news of the lost fleet; the first note on day 56).
export const FILMS = {
  opening: { file: "opening_the-paper-and-the-long", cards: [
    ["redoubt", "A CENTURY AGO, THE CHARTER LEASED OUT FORTY SYSTEMS.", ""],
    ["yard", "BRACE BUILT THE HULLS. THE LONG TOOK SEVEN DAYS.", ""],
    ["outer", "FORTY-ONE YEARS AGO, THE OUTER WORLDS STOPPED PAYING.", ""],
    ["flight", "BOTH FLEETS WENT LONG. NEITHER CAME OUT.", "Both fleets went Long on the same day, toward the same empty system."],
    ["shoal", "THE CHARTER SAID RECALLED. THE DOCKS CALL IT THE SHOAL.", "No news came on the eighth day, or in any year since. The ships that went looking are still out there."],
    ["paper", "AFTER THAT, EVERYTHING WAS PAPER.", "The Greyline Trust wrote the paper on nearly every hull in the Tail. It still holds the paper on the ships that never came back. We do not say it is raining. We say payment is due."],
    ["quay", "SIX REMNANT SHIPS. THREE POLITIES. ONE TRUST.", ""],
    ["exchange", "CLEAN FREIGHT DOES NOT ALWAYS BEAT THE CLOCK.", ""],
    ["pad", "A CAPTAIN. A CREW. AN OLD SHIP AND HER PAPER.", "The log has a captain now. Cast off."],
    ["span", "THE MARIGOLD COMPACT", "Debt is the weather.", "mark"]] },
  commission: { file: "cutscene_01_commission-day", cards: [["paper", "THE WILL IS READ. THE PAPER IS YOURS.", ""], ["stamp", "FIFTY-SIX DAYS TO THE FIRST NOTE.", ""]] },
  span: { file: "cutscene_02_first-jump", cards: [["span", "FIRST SPAN", "Seven days in the Long.", "end"], ["engine", "EVERY SHIP HAS A SOUND SHE MAKES.", ""], ["bridge", "THE LONG IS NOT A HIGHWAY. IT IS A SEA.", ""], ["flight", "SEVEN DAYS. NEW SKY.", ""]] },
  loss: { file: "cutscene_03_first-loss", cards: [] },
  audit: { file: "cutscene_04_the-audit", cards: [["trust", "NO SPITE IN THE CLERKS. ONLY THE INK.", ""], ["paper", "INTEREST DOES NOT SLEEP IN THE LONG.", ""], ["kiteout", "PAY, OR RUN.", "", "end"]] },
  berth: { file: "cutscene_05_the-last-berth", cards: [["berth", "THE PAPER IS STILL THE PAPER.", ""]] },
};
