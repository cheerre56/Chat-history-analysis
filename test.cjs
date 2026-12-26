// Run with node --test test.cjs (Node 20+). No chat data required.
const test = require("node:test");
const assert = require("node:assert/strict");
const src = require("node:fs")
  .readFileSync(__dirname + "/index.html", "utf8")
  .split("<script>")[1]
  .split("</script>")[0];
new Function(src);
const { parse, merge, analyze } = new Function(
  src.slice(0, src.indexOf("function pick")) +
    "\n" +
    src.slice(src.indexOf("function analyze"), src.indexOf("function gapUI")) +
    "\nreturn {parse,merge,analyze}",
)();
const json = (m) => parse(JSON.stringify({ messages: [m] }));
test("LINE multiline, media, AM/PM, duplicate preservation", () => {
  const f = parse(
    "\uFEFF2025/01/01 星期三\r\n上午12:01\tLin, 芳\tHi\nthere\n下午01:22\t王\t[貼圖]\n下午01:22\t王\t[貼圖]\n13:23\t王收回訊息",
  );
  assert.equal(f.rows[0].s, "Hi\nthere");
  assert.equal(new Date(f.rows[0].t).getHours(), 0);
  assert.equal(new Date(f.rows[1].t).getHours(), 13);
  assert.deepEqual(
    f.rows.map((r) => r.k),
    ["文字", "貼圖", "貼圖", "收回"],
  );
  assert.equal(merge([f, f], true).rows.length, 4);
  assert.equal(merge([f, f], false).rows.length, 8);
});
test("WhatsApp Android, iOS and date order", () => {
  const f = parse("31/12/24, 13:11 - M: one\n31/12/24, 14:11 - messages encrypted");
  assert.equal(f.events.length, 1);
  assert.equal(f.rows[0].n, "M");
  const g = parse("[01/02/2025, 11:12:13 PM] A: Hi", "mdy");
  assert.equal(new Date(g.rows[0].t).getMonth(), 0);
  assert.equal(new Date(g.rows[0].t).getHours(), 23);
});
test("Telegram rich text", () => {
  const p = json({ from: "A", date_unixtime: "1700000000", text: ["a", { text: "b" }] });
  assert.equal(p.platform, "Telegram");
  assert.equal(p.rows[0].s, "ab");
});
test("Messenger misdecoded UTF-8", () => {
  const p = json({
    sender_name: "A",
    timestamp_ms: 1700000000000,
    content: Buffer.from("週末").toString("latin1"),
  });
  assert.equal(p.rows[0].s, "週末");
  assert.equal(p.platform, "Messenger");
});
test("Discord attachment", () => {
  const p = json({
    author: { name: "A" },
    timestamp: "2025-01-01T23:00:00Z",
    attachments: [{ fileName: "a.jpg" }],
  });
  assert.equal(p.platform, "Discord");
  assert.equal(p.rows[0].k, "照片");
});
test("session boundaries and replies", () => {
  const { members, links, longest } = analyze(
    parse("2025/01/02\n01:00\tA\tHi\n01:01\tB\tHi\n01:02\tA\tBye\n02:02\tB\tHi").rows,
  );
  assert.equal(members[0].med, 60);
  assert.equal(members[1].opens, 1);
  assert.equal(longest, 120);
  assert.deepEqual(links, [["A", "B", 2]]);
});
test("unsupported inputs fail visibly", () => {
  for (const input of ["{}", "random text", "2025/02/29\n13:05\tA\tbad"]) assert.throws(() => parse(input));
});
