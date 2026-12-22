/* SSGMS saves, for the Start page: everything the suite keeps in this browser as one backup file, and the party and the campaign
   as a spreadsheet (.xlsx) that Google Sheets, Excel or LibreOffice can open, edit and hand back. Nothing leaves this computer. */
(function () {
  "use strict";
  var PT = "ssgms-party-tracker-v1", CL = "ssgms_campaign_live";
  function read(k) { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch (e) { return null; } }
  function ours(k) { return /^(ssgms|knight-|dm-shield-nofs|char-tracker-nofs)/.test(k) && k !== "ssgms_reload" && k !== "ssgms_table_code"; }
  function dl(name, blob) { var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 2000); }
  function stamp() { var d = new Date(), z = function (n) { return ("0" + n).slice(-2); }; return d.getFullYear() + "-" + z(d.getMonth() + 1) + "-" + z(d.getDate()); }
  function tellTabs() { try { localStorage.setItem("ssgms_reload", String(Date.now())); localStorage.removeItem("ssgms_reload"); } catch (e) {} }

  /* ---------- backup: every save in one file ---------- */
  function backup() {
    var keys = {}, n = 0;
    for (var i = 0; i < localStorage.length; i++) { var k = localStorage.key(i); if (ours(k)) { keys[k] = localStorage.getItem(k); n++; } }
    dl("SSGMS_backup_" + stamp() + ".json", new Blob([JSON.stringify({ ssgmsBackup: 1, at: new Date().toISOString(), keys: keys })], { type: "application/json" }));
    return n;
  }
  function checkBackup(text) {
    var o; try { o = JSON.parse(text); } catch (e) { return null; }
    if (!o || o.ssgmsBackup !== 1 || !o.keys || typeof o.keys !== "object") return null;
    var ks = Object.keys(o.keys).filter(function (k) { return ours(k) && typeof o.keys[k] === "string"; });
    return ks.length ? { at: o.at, names: ks, keys: o.keys } : null;
  }
  function restore(b) {
    var old = {}, i, k; for (i = 0; i < localStorage.length; i++) { k = localStorage.key(i); if (ours(k)) old[k] = localStorage.getItem(k); }
    try {
      Object.keys(old).forEach(function (x) { localStorage.removeItem(x); });
      b.names.forEach(function (x) { localStorage.setItem(x, b.keys[x]); });
    } catch (e) {                                                                   /* no room: put back what was there */
      b.names.forEach(function (x) { try { localStorage.removeItem(x); } catch (y) {} });
      Object.keys(old).forEach(function (x) { try { localStorage.setItem(x, old[x]); } catch (y) {} });
      return false;
    }
    tellTabs(); return true;
  }

  /* ---------- the tables ---------- [heading, path or function, kind: s text, n number, r read only, width] */
  function at(o, p) { return p.split(".").reduce(function (a, k) { return a == null ? a : a[k]; }, o); }
  function setAt(o, p, v) { var ks = p.split("."), l = ks.pop(); ks.forEach(function (k) { if (!o[k] || typeof o[k] !== "object") o[k] = {}; o = o[k]; }); o[l] = v; }
  var TABLES = [
    { name: "Party", from: function (d) { var c = (d.party && d.party.chars) || {}; return ((d.party && d.party.ids) || Object.keys(c)).filter(function (i) { return c[i]; }).map(function (i) { return [i, c[i]]; }); },
      cols: [["Name", "name", "s", 24], ["Player", "player", "s", 16], ["Race", "race", "s", 14], ["Class", "cls", "s", 14], ["Subclass", "sub", "s", 20], ["Level", "level", "r", 8], ["AC", "ac", "n", 7], ["HP now", "hp.cur", "n", 9], ["HP max", "hp.max", "n", 9], ["Speed", "speed", "n", 8], ["XP", "xp", "n", 9], ["Platinum", "coins.pp", "n", 9], ["Gold", "coins.gp", "n", 8], ["Silver", "coins.sp", "n", 8], ["Copper", "coins.cp", "n", 8], ["Equipment", "equip", "s", 60], ["Loot", "loot", "s", 40], ["Session notes", "sessionNotes", "s", 50], ["Quest notes", "questNotes", "s", 50]] },
    { name: "Places", list: "places", cols: [["Name", "name", "r", 24], ["Kind", "kind", "r", 12], ["Size", "tsize", "r", 16], ["People", "pop", "r", 10], ["Shops", function (p) { return (p.shops || []).map(function (s) { return s.name + " (" + s.kind + ", " + s.keeper + ")"; }).join("; "); }, "r", 60], ["Rumours", function (p) { return (p.rumours || []).map(function (r) { return typeof r === "string" ? r : r.text || r.t || ""; }).join(" / "); }, "r", 60], ["Your notes", "notes", "s", 60]] },
    { name: "People", list: "people", grows: true, cols: [["Name", "name", "s", 24], ["Place", "place", "s", 20], ["Role", "role", "s", 24], ["Trait", "trait", "s", 18], ["Wants", "wants", "s", 40], ["Secret", "secret", "s", 40], ["Attitude", "attitude", "n", 9], ["Status", "status", "s", 12], ["Your notes", "notes", "s", 50]] },
    { name: "Powers", list: "factions", cols: [["Name", "name", "s", 26], ["Seat", "seat", "r", 18], ["Leader", "leader", "s", 20], ["Wants", "wants", "s", 40], ["Power", "power", "n", 8], ["Standing", "standing", "n", 9], ["Your notes", "notes", "s", 50]] },
    { name: "Adventures", list: "threads", cols: [["Title", "title", "r", 28], ["Site", "site", "r", 18], ["Level", "level", "r", 8], ["From", "from", "r", 18], ["Giver", "giver", "s", 20], ["Hook", "hook", "s", 70], ["Status", "status", "s", 14], ["Your notes", "notes", "s", 50]] },
    { name: "Log", list: "log", readOnly: true, cols: [["Day", "day", "r", 7], ["What happened", "text", "r", 110]] }
  ];
  function rowsOf(t, d) { if (t.from) return t.from(d); var l = (d.camp && d.camp[t.list]) || []; return l.map(function (o, i) { return [o.id != null ? String(o.id) : "row " + (i + 1), o]; }); }
  function val(c, o) { var v = typeof c[1] === "function" ? c[1](o) : at(o, c[1]); return v == null ? "" : v; }
  function data() { return { party: read(PT), camp: read(CL) }; }

  /* ---------- writing .xlsx ---------- */
  var CRC = (function () { var t = []; for (var n = 0; n < 256; n++) { var c = n; for (var k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  function crc(b) { var c = 0xFFFFFFFF; for (var i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
  function zip(files) {
    var enc = new TextEncoder(), parts = [], dir = [], off = 0;
    files.forEach(function (f) {
      var n = enc.encode(f[0]), b = enc.encode(f[1]), c = crc(b), h = new DataView(new ArrayBuffer(30));
      h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x800, true); h.setUint16(12, 33, true); h.setUint32(14, c, true); h.setUint32(18, b.length, true); h.setUint32(22, b.length, true); h.setUint16(26, n.length, true);
      parts.push(h.buffer, n, b);
      var e = new DataView(new ArrayBuffer(46)); e.setUint32(0, 0x02014b50, true); e.setUint16(4, 20, true); e.setUint16(6, 20, true); e.setUint16(8, 0x800, true); e.setUint16(14, 33, true); e.setUint32(16, c, true); e.setUint32(20, b.length, true); e.setUint32(24, b.length, true); e.setUint16(28, n.length, true); e.setUint32(42, off, true);
      dir.push(e.buffer, n); off += 30 + n.length + b.length;
    });
    var dl2 = dir.reduce(function (a, x) { return a + x.byteLength; }, 0), z = new DataView(new ArrayBuffer(22));
    z.setUint32(0, 0x06054b50, true); z.setUint16(8, files.length, true); z.setUint16(10, files.length, true); z.setUint32(12, dl2, true); z.setUint32(16, off, true);
    return new Blob(parts.concat(dir, [z.buffer]), { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
  }
  function x(s) { return String(s).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  function col(i) { var s = ""; i++; while (i) { s = String.fromCharCode(65 + (i - 1) % 26) + s; i = Math.floor((i - 1) / 26); } return s; }
  function cell(r, c, v, st) {
    var ref = col(c) + r;
    return typeof v === "number" && isFinite(v) ? '<c r="' + ref + '" s="' + st + '"><v>' + v + "</v></c>" : '<c r="' + ref + '" s="' + st + '" t="inlineStr"><is><t xml:space="preserve">' + x(String(v).slice(0, 32000)) + "</t></is></c>";
  }
  var NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"', HD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
  function sheet(widths, rows, freeze) {
    return HD + "<worksheet " + NS + ">" + (freeze ? '<sheetViews><sheetView workbookViewId="0"><pane xSplit="2" ySplit="1" topLeftCell="C2" activePane="bottomRight" state="frozen"/></sheetView></sheetViews>' : "") +
      "<cols>" + widths.map(function (w, i) { return '<col min="' + (i + 1) + '" max="' + (i + 1) + '" width="' + w + '" customWidth="1"/>'; }).join("") + "</cols><sheetData>" +
      rows.map(function (r, i) { return '<row r="' + (i + 1) + '">' + r.map(function (c, j) { return cell(i + 1, j, c[0], c[1]); }).join("") + "</row>"; }).join("") + "</sheetData></worksheet>";
  }
  function workbook() {
    var d = data(), sheets = [];
    TABLES.forEach(function (t) {
      var rows = rowsOf(t, d); if (!rows.length) return;
      sheets.push([t.name, sheet([12].concat(t.cols.map(function (c) { return c[3]; })), [[["Ref", 1]].concat(t.cols.map(function (c) { return [c[0], c[2] === "r" ? 1 : 2]; }))].concat(rows.map(function (r) {
        return [[r[0], 3]].concat(t.cols.map(function (c) { return [val(c, r[1]), c[2] === "r" ? 3 : 4]; }));
      })), true)]);
    });
    if (!sheets.length) return null;
    var help = ["How this workbook works", "Red headings are yours to change. Brown headings are for reading: changes there are not loaded back.", "Leave the Ref column alone. It is how each row finds its way home.", "To add somebody new, write a row at the bottom of the People sheet and leave its Ref empty.", "Removing a row here removes nothing from the suite.", "When you are done, save or download the workbook as .xlsx, then press Load a spreadsheet on the SSGMS Start page. It shows you the changes before it makes them."];
    sheets.unshift(["Read me", sheet([110], help.map(function (h, i) { return [[h, i ? 4 : 2]]; }))]);
    var files = [["[Content_Types].xml", HD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>' + sheets.map(function (s, i) { return '<Override PartName="/xl/worksheets/sheet' + (i + 1) + '.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'; }).join("") + "</Types>"],
      ["_rels/.rels", HD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'],
      ["xl/workbook.xml", HD + "<workbook " + NS + ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>' + sheets.map(function (s, i) { return '<sheet name="' + x(s[0]) + '" sheetId="' + (i + 1) + '" r:id="rId' + (i + 1) + '"/>'; }).join("") + "</sheets></workbook>"],
      ["xl/_rels/workbook.xml.rels", HD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + sheets.map(function (s, i) { return '<Relationship Id="rId' + (i + 1) + '" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet' + (i + 1) + '.xml"/>'; }).join("") + '<Relationship Id="rId' + (sheets.length + 1) + '" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'],
      ["xl/styles.xml", HD + "<styleSheet " + NS + '><fonts count="3"><font><sz val="11"/><name val="Georgia"/></font><font><b/><sz val="11"/><color rgb="FFFFF7E6"/><name val="Georgia"/></font><font><sz val="11"/><color rgb="FF6B5838"/><name val="Georgia"/></font></fonts><fills count="5"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF4A3320"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FF8B1D12"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFF6EDD7"/></patternFill></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="5"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/><xf numFmtId="0" fontId="1" fillId="3" borderId="0" xfId="0" applyFont="1" applyFill="1"/><xf numFmtId="0" fontId="2" fillId="4" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>']];
    sheets.forEach(function (s, i) { files.push(["xl/worksheets/sheet" + (i + 1) + ".xml", s[1]]); });
    return zip(files);
  }
  function saveSheet() {
    var b = workbook(); if (!b) return false;
    var c = read(CL), n = ((c && c.name) || "Party").replace(/[^A-Za-z0-9]+/g, "_"); dl("SSGMS_" + n + "_" + stamp() + ".xlsx", b); return true;
  }

  /* ---------- reading .xlsx ---------- */
  async function unzip(buf) {
    var v = new DataView(buf), u = new Uint8Array(buf), e = u.length - 22, out = {};
    while (e >= 0 && v.getUint32(e, true) !== 0x06054b50) e--;
    if (e < 0) throw new Error("not a workbook");
    var n = v.getUint16(e + 10, true), p = v.getUint32(e + 16, true), dec = new TextDecoder();
    for (var i = 0; i < n; i++) {
      if (v.getUint32(p, true) !== 0x02014b50) throw new Error("not a workbook");
      var how = v.getUint16(p + 10, true), size = v.getUint32(p + 20, true), nl = v.getUint16(p + 28, true), xl = v.getUint16(p + 30, true), cl = v.getUint16(p + 32, true), off = v.getUint32(p + 42, true);
      var name = dec.decode(u.subarray(p + 46, p + 46 + nl)); p += 46 + nl + xl + cl;
      if (!/\.(xml|rels)$/.test(name)) continue;
      var s = off + 30 + v.getUint16(off + 26, true) + v.getUint16(off + 28, true), b = u.subarray(s, s + size);
      out[name] = how === 0 ? dec.decode(b) : await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).text();
    }
    return out;
  }
  function xml(t) { return new DOMParser().parseFromString(t || "<x/>", "application/xml"); }
  function tags(n, t) { return Array.prototype.slice.call(n.getElementsByTagNameNS("*", t)); }
  function words(n) { return tags(n, "t").filter(function (t) { return !t.parentNode || t.parentNode.localName !== "rPh"; }).map(function (t) { return t.textContent; }).join(""); }
  async function readBook(buf) {
    var f = await unzip(buf), shared = tags(xml(f["xl/sharedStrings.xml"]), "si").map(words), rel = {}, book = {};
    tags(xml(f["xl/_rels/workbook.xml.rels"]), "Relationship").forEach(function (r) { rel[r.getAttribute("Id")] = r.getAttribute("Target").replace(/^\/?(xl\/)?/, "xl/"); });
    tags(xml(f["xl/workbook.xml"]), "sheet").forEach(function (s) {
      var id = s.getAttribute("r:id") || s.getAttributeNS("http://schemas.openxmlformats.org/officeDocument/2006/relationships", "id");
      book[s.getAttribute("name")] = tags(xml(f[rel[id]]), "row").map(function (r) {
        var row = [];
        tags(r, "c").forEach(function (c, i) {
          var m = /^([A-Z]+)/.exec(c.getAttribute("r") || ""), k = m ? m[1].split("").reduce(function (a, l) { return a * 26 + l.charCodeAt(0) - 64; }, 0) - 1 : i, t = c.getAttribute("t"), vv = tags(c, "v")[0], raw = vv ? vv.textContent : "";
          row[k] = t === "s" ? shared[+raw] || "" : t === "inlineStr" ? words(c) : t === "str" ? raw : t === "b" ? raw === "1" : t === "e" ? null : raw === "" ? "" : Number(raw);
        });
        return row;
      });
    });
    return book;
  }
  /* What would change? Nothing is written here. */
  async function compare(buf) {
    var book = await readBook(buf), d = data(), changes = [], skipped = [], known = 0;
    TABLES.forEach(function (t) {
      var rows = book[t.name]; if (!rows || !rows.length || t.readOnly) return;
      var head = rows[0].map(function (h) { return String(h == null ? "" : h).trim(); }), ref = head.indexOf("Ref"); if (ref < 0) return;
      known++;
      var mine = {}; rowsOf(t, d).forEach(function (r) { mine[r[0]] = r[1]; });
      rows.slice(1).forEach(function (row) {
        var id = String(row[ref] == null ? "" : row[ref]).trim(), o = mine[id], nm = String(row[head.indexOf(t.cols[0][0])] || "").trim();
        if (!id) {
          if (!t.grows || !nm || !d.camp) return;
          var fresh = { id: "", place: "", attitude: 0, status: "about", notes: "", name: "", role: "", trait: "", wants: "", secret: "" };
          t.cols.forEach(function (c) { var i = head.indexOf(c[0]), v = i < 0 ? undefined : row[i]; if (v == null || v === "") return; if (c[2] === "n") { if (isFinite(+v)) fresh[c[1]] = +v; } else fresh[c[1]] = String(v); });
          changes.push({ add: t.list, o: fresh, say: "New person: " + nm + (fresh.place ? ", in " + fresh.place : "") }); return;
        }
        if (!o) { skipped.push(t.name + ": " + (nm || id)); return; }
        t.cols.forEach(function (c) {
          var i = head.indexOf(c[0]); if (i < 0 || c[2] === "r") return;
          var v = row[i], was = val(c, o); if (v === null) { skipped.push(t.name + ", " + nm + ": " + c[0] + " holds an error"); return; } if (v === undefined) v = "";
          if (c[2] === "n") { if (v === "" || !isFinite(+v)) { if (v !== "" || was !== "") skipped.push(t.name + ", " + nm + ": " + c[0] + " is not a number"); return; } v = +v; if (v === +(was || 0)) return; }
          else { v = String(v).replace(/\r\n?/g, "\n"); if (v === String(was).replace(/\r\n?/g, "\n")) return; if (String(was).length > 32000) { skipped.push(t.name + ", " + nm + ": " + c[0] + " is too long for a spreadsheet"); return; } if (c[1] === "name" && !v.trim()) return; }
          changes.push({ t: t.name, id: id, path: c[1], v: v, say: t.name + ", " + (at(o, t.cols[0][1]) || nm) + ": " + c[0] + " " + (String(was) === "" ? "is now" : String(was).length > 40 ? "changed, now" : "from \u201c" + was + "\u201d to") + " \u201c" + (String(v).length > 60 ? String(v).slice(0, 57) + "..." : v) + "\u201d" });
        });
      });
    });
    return known ? { changes: changes, skipped: skipped } : null;
  }
  function apply(plan) {
    var d = data(), was = [localStorage.getItem(PT), localStorage.getItem(CL)], p = false, c = false;
    plan.changes.forEach(function (h) {
      if (h.add) { var top = d.camp[h.add].reduce(function (a, o) { var m = /(\d+)$/.exec(o.id || ""); return m ? Math.max(a, +m[1]) : a; }, 0); h.o.id = "np" + (top + 1); d.camp[h.add].push(h.o); c = true; return; }
      var t = TABLES.filter(function (q) { return q.name === h.t; })[0], r = rowsOf(t, d).filter(function (q) { return q[0] === h.id; })[0]; if (!r) return;
      setAt(r[1], h.path, h.v); if (t.from) p = true; else c = true;
    });
    try { if (p) localStorage.setItem(PT, JSON.stringify(d.party)); if (c) localStorage.setItem(CL, JSON.stringify(d.camp)); }
    catch (e) { [PT, CL].forEach(function (k, i) { try { if (was[i] == null) localStorage.removeItem(k); else localStorage.setItem(k, was[i]); } catch (y) {} }); return false; }
    tellTabs(); return true;
  }
  window.SSGMSSave = { backup: backup, checkBackup: checkBackup, restore: restore, saveSheet: saveSheet, workbook: workbook, compare: compare, apply: apply, data: data };
})();
