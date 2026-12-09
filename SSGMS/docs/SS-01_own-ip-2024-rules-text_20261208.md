# SS-01: 2024 rules text in SSGMS (Party Tracker, Character Forge, and their copies): own IP?
LegalEagle (Paralegal), 2026-12-08 17:23-17:25 PT. Research, not legal advice; LegalEagle is not a lawyer. Anything binding goes to real counsel.
Outward line on each item: verified / NOT verified / owner's yes needed.

## Why it matters
github.com/bigdadmike/TheDragonLair is PUBLIC (gh api, 17:3x: "private": false) and carries SSGMS\ with the same text as C:\Scripts\SSGMS. Only SRD 5.2.1 is open (CC-BY-4.0). Wizards' Creator FAQ: content not in the SRD, and the Basic Rules, may not be used [verified 12-01 for K3, re-read 12-08 17:1x]. So anything below that is NOT in the SRD is outside the license.

## The background rule (so the list below is read right)
Game rules as such (numbers, procedures) are generally not protected by copyright in the US; the words that express them, distinctive names and the trademarks are. [general principle, NOT verified for this case: a counsel question]. That is why the list separates "trademark / product names" (clear must) from "non-SRD options with our own short paraphrase" (owner's call, I recommend out of the public copy).

## MUST: reword or remove in the public copy
Counts are per file in the public repo (grep, 17:3x). The same text is in C:\Scripts\SSGMS.
1. **"Leomund's Tiny Hut"** -> **"Tiny Hut"** (the SRD's own name; named wizards' spells were renamed in the SRD to avoid Wizards' marks). Party Tracker line 1571; Character Forge; the four per-PC trackers (Kaelen, Torin, Vaelen, Vespera). [verified present]
2. **"Stylized D&D Paper Character Sheet ... Formatted like an official tabletop character sheet"** (Character Forge, the Paper tab; the 4 per-PC trackers). Rename to "Paper Sheet", drop "D&D" and "official". "D&D" is Wizards' trademark and "like an official sheet" invites a trade-dress complaint. The code id `dnd-paper-sheet` can stay (not shown). [verified present; the sheet's look NOT compared with Wizards' sheet]
3. **"Ravenloft: The Horrors Within" and Shadow Sorcery.** Party Tracker 539, 912-913 and the Character Forge glossary: "A Shadow Sorcery feature from Ravenloft: The Horrors Within ..." Shadow Sorcery is not an SRD subclass and the book name is a Wizards product mark. Remove the two glossary entries and the "(Shadow Sorcery: Shadow Spells, Power of Shadow)" text in the class row (say "Subclass feature"). [verified present]
4. **Attribution.** The tools say "SRD 5.2, CC BY 4.0 Wizards of the Coast". Put the full SRD 5.2.1 statement once in SSGMS\README.md and in each tool's About/footer:
   This work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
   [first sentence verified via a mirror (K3); the second NOT verified word for word: the official PDF fetch was refused tonight]
   And change "Rules basis: 2024 rules (PHB 2024 / SRD 5.2)" (Party Tracker 1495) to "Rules basis: SRD 5.2.1". The Player's Handbook is not our basis in a public tool.

## OWNER'S CALL (I recommend: out of the public copy, kept for the family table locally)
5. **Non-SRD options with our paraphrased rules text**, all in the public repo:
   - Subclasses: Battle Master (Fighter), Beast Master (Ranger), War Domain (Cleric). These are the family's PCs (Torin, Kaelen, Vespera), with feature lists.
   - Backgrounds: 12 of the 16 in `CF.BACKGROUNDS` (Party Tracker ~1520-1537 and the Forge) are not SRD: Artisan, Charlatan, Entertainer, Farmer, Guard, Guide, Hermit, Merchant, Noble, Sailor, Scribe, Wayfarer. The SRD has Acolyte, Criminal, Sage, Soldier. [K3: 4 backgrounds, verified]
   - Origin feats in those rows and in the glossary: Crafter, Musician, Tough, Healer, Lucky, Tavern Brawler (e.g. Party Tracker 932, the Lucky entry). Feat picker list: War Caster, Great Weapon Master, Resilient. The SRD has 17 feats (Alert, Magic Initiate, Savage Attacker, Skilled, Ability Score Improvement, Grappler, four fighting styles, seven boons). [K3 count from a secondary source, NOT verified against the PDF]
   - Spells: "Toll the Dead" (Vespera; the cantrip tables). I believe it is not in the SRD 5.2.1. [NOT verified] The other ~300 spell names were not checked one by one.
   The cleanest fix: the public build ships SRD-only tables; the four PCs and the non-SRD rows move into a local campaign file the table loads (not in the repo). Second best: keep the names only, with "see your book", and no rules text. Either way: owner's yes.
6. **Real names in a public repo (privacy, not IP).** a family member's first name (Vaelen's player: Party Tracker 375 and the roster line, the Forge, the Start page, Player Scroll, the Vaelen tracker; 1-4 per file) and "Michael (DM)". If a family first name is family, take his name out of the public copy. [verified present; owner's yes needed]
7. **Outbound links.** `dnd2024.wikidot.com` (Party Tracker, Character Forge, DM Shield x5, the 4 trackers) is a fan wiki that, as far as I know, hosts 2024 book text beyond the SRD. Linking is not copying, but a public tool should point at licensed sources: keep D&D Beyond (official) and 5e24srd.com (SRD), drop the wiki. [NOT verified what the wiki hosts today]

## CLEAR
- The SRD subclasses (Berserker, Lore, Life, Land, Champion, Open Hand, Devotion, Hunter, Thief, Draconic, Fiend, Evoker) and SRD species (incl. Wood Elf lineage) are inside the license with attribution.
- The D&D Beyond export helper and "Search D&D Beyond" button name the service to say what they talk to (nominative use). Fine without a logo. [general principle, NOT verified]
- Character names (Kaelen Thornmantle, Torin Ironstride, Vaelen Ashwhisper, Sister Vespera Goldvein, Briarhollow, Pyra, Ash) are ours. No Forgotten Realms / Eberron / Greyhawk names, no Beholder / Mind Flayer / other Wizards monsters found (grep of ~45 marks, 17:2x).

## NOT checked
- The official SRD 5.2.1 PDF (fetch refused tonight): the spell, feat and item lists are not compared against it line by line.
- The DM's Toolkit API (apisearch.thedmstoolkit.com) terms of use, which two tools call.
- Whether our paraphrases are close to the 2024 books' exact wording: I did not compare them with the books.
- Map Forge, Journey Forge, Campaign Forge/Tracker and Card Forge beyond the counts in the table above; the DM Shield beyond those counts (it carries the wiki links and a family first name).
- GitHub history: removing text now does not remove it from earlier commits. If the owner wants it gone from history too, that is Coach's call (only Coach pushes).

## Who does what (suggested)
- Items 1-4: a small code card for SSGMS (any coder), after the owner's yes on 5-7 so it is one pass. Nothing is pushed during the push: Coach pushes afterwards.

## ADDENDUM 17:43 PT: Forgotten Realms gods in the public SSGMS (found while looking at the DM Shield)
Wizards' Forgotten Realms setting is not in the SRD. These names are in the public files (grep counts):
- **Torm** ("the chapel of Torm", "the white gauntlet of Torm", "god of duty and loyalty"): the PC story of Vespera and Torin. Party Tracker line 774, Character Forge, and the four per-PC trackers (5 each). MUST change in the public copy.
- **Lathander, Tymora, Chauntea** (and one **Cormyr** in a comment): the DM Forge tables, DM Shield line 777-778 and Campaign Forge (6 / 6 / 5): patrons ("A temple of Lathander, Chauntea or Tymora"), "Made by: Priests of Lathander/Tymora", boons "Lathander's Favour", "Tymora's Wink", "Blessing of Chauntea". The comment says "Cormyr names made generic" but the gods stayed. MUST change in the public copy.
Fix: our own gods (Shakespeare or Gandor to name them; one each for dawn, luck, harvest, duty), the same swap in all seven files. Added to card SS-14.
No other Realms, Greyhawk, Eberron, Ravenloft-place or Wizards-monster names found across all 20 SSGMS files (grep of ~70 names, 17:44).
