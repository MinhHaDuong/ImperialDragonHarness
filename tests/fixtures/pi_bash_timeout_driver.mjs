// Drives adapters/pi/extensions/idh-guard.ts against a fake pi.on registry.
// Prints one JSON object: what the handlers did for four scripted bash calls.
import { pathToFileURL } from "node:url";

const ext = (await import(pathToFileURL(process.argv[2]).href)).default;
const handlers = {};
ext({ on: (name, fn) => { handlers[name] = fn; }, sendMessage() {} });

const ctx = { sessionManager: { getSessionId: () => "s", getCwd: () => process.cwd() } };
const timeoutError = (input) => [{ type: "text", text: `Command timed out after ${input.timeout} seconds` }];

async function run(id, toolName, input, content, isError) {
  const call = { toolName, toolCallId: id, input };
  await handlers.tool_call(call);
  if (typeof content === "function") content = content(input);
  const res = await handlers.tool_result({ toolName, toolCallId: id, input, content, isError }, ctx);
  const text = res ? res.content.map((c) => c.text).join("") : "";
  return { timeout: input.timeout, noted: /harness default/.test(text) };
}

const out = {
  untimed: await run("a", "bash", { command: "echo hi" }, timeoutError, true),
  explicit: await run("b", "bash", { command: "echo hi", timeout: 30 }, timeoutError, true),
  untimedOk: await run("c", "bash", { command: "echo hi" }, [{ type: "text", text: "hi" }], false),
  ownTimeoutText: await run("e", "bash", { command: "curl x" }, [{ type: "text", text: "curl: (28) Connection timed out" }], true),
  inline1200: await run("f", "bash", { command: "timeout 1200 uv run pytest tests/ -q" }, timeoutError, true),
  inlineMinutes: await run("g", "bash", { command: "  timeout -k 10 --foreground 20m make check" }, timeoutError, true),
  inline30: await run("h", "bash", { command: "timeout 30 sleep 100" }, timeoutError, true),
  inlineHuge: await run("i", "bash", { command: "timeout 99999999 sleep 1" }, timeoutError, true),
  inlineExplicit: await run("j", "bash", { command: "timeout 1200 make", timeout: 45 }, timeoutError, true),
  inlineUnknownForm: await run("k", "bash", { command: "cd x && timeout 1200 make" }, timeoutError, true),
  inlineNoBound: await run("l", "bash", { command: "echo timeout 1200" }, timeoutError, true),
  nonBash: await run("d", "read", { path: "/nonexistent" }, timeoutError, true),
};
console.log(JSON.stringify(out));
