/**
 * IDH dirty-reset guard adapter for Pi (ticket 0809).
 *
 * The guard owns the decision; this extension only normalizes input and
 * carries the decision. It registers a `tool_call` handler for the bash
 * tool, feeds the canonical `scripts/guard-destructive-bash.sh` the same
 * JSON payload the Claude Code and Codex PreToolUse hooks feed it
 * (`tool_input.command` plus the session cwd), and translates its exit
 * code: 0 allows, 2 blocks with the guard's own stderr reason.
 *
 * The guard is fail-open by design (a broken guard must not brick every
 * bash call), so infra failures here allow too: a missing script, a
 * failed spawn or a timeout returns undefined rather than blocking.
 * Pi's own fail-safe (a throwing handler blocks the tool) is therefore
 * narrowed by catching everything: this adapter carries the guard's
 * decision, including its fail-open doctrine, and never invents one.
 *
 * The guard is located through the same seam as the skills: this file is
 * reached through a projected symlink (~/.pi/agent/extensions/idh-guard.ts
 * -> the harness checkout), so realpath of the self module resolves to the
 * canonical tree and scripts/guard-destructive-bash.sh is found under it.
 *
 * Session start: the same extension also carries the session
 * context. Pi has a `session_start` event but no hook whose stdout becomes
 * context, so on a fresh session it runs `scripts/on-start-context.sh` itself and
 * queues the stdout as a custom message delivered with the next user turn
 * (`deliverAs: "nextTurn"`; measured on Pi 1.3.0 to reach the model). The
 * script's Claude-only lines stay silent because CLAUDE_PROJECT_DIR is
 * removed from its environment. Fail-open: nothing is injected on any failure.
 *
 * Skill case notes (ticket 1405, pilot 1394): Pi has no Skill tool, a skill
 * loads when the model reads `skills/<name>/SKILL.md`. A `tool_result`
 * handler on `read` feeds `scripts/skill-case-notes.sh` the payload the
 * Claude PostToolUse hook gets (`tool_input.skill`, session id, cwd) and
 * appends its additionalContext to the read result. The script owns the
 * once-per-session marker, the project lookup and the log. Fail-open.
 *
 * Conditional rules (ticket 1424): Claude Code loads a rule whose `paths:`
 * globs match a file the session touches; Pi does not. The same
 * `tool_result` handler, on read, write, edit and bash (their inputs carry
 * `path` or `command`, probe 2026-11-01 on Pi 1.4.0), feeds
 * `scripts/conditional_rules.py` the Codex-shaped payload and appends the rule
 * bodies it returns. The script owns matching, the marker and the log. Fail-open.
 *
 * Default bash timeout (ticket 1648): Pi's bash tool applies no timeout unless
 * the agent passes `timeout` (seconds), so one runaway command can consume a
 * whole session. The `tool_call` handler sets `timeout` on a bash call that
 * carries none (Pi then kills the process tree and returns an error), and
 * remembers the call id so the `tool_result` handler can say, on a timeout
 * error, that the harness default fired. The default is DEFAULT_BASH_TIMEOUT_S,
 * overridable by IDH_PI_BASH_TIMEOUT_S (positive and at most 2147483, Pi's maximum; otherwise ignored).
 * An explicit agent `timeout` always wins. A command that starts with its own
 * `timeout [opts] N` (ticket 1653) gets a tool timeout just above N when that
 * exceeds the default, and no note.
 */

import { spawnSync } from "node:child_process";
import { existsSync, realpathSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const GUARD_RELATIVE = join("scripts", "guard-destructive-bash.sh");
const GUARD_TIMEOUT_MS = 5000;
const ON_START_RELATIVE = join("scripts", "on-start-context.sh");
const ON_START_TIMEOUT_MS = 30000;
const CASE_NOTES_RELATIVE = join("scripts", "skill-case-notes.sh");
const CASE_NOTES_TIMEOUT_MS = 10000;
const RULES_RELATIVE = join("scripts", "conditional_rules.py");
const RULES_TIMEOUT_MS = 10000;
const RULES_TOOLS = new Set(["read", "write", "edit", "bash"]);
const DEFAULT_BASH_TIMEOUT_S = 600;
/** Pi rejects a bash timeout above this many seconds (resolveTimeoutMs). */
const MAX_BASH_TIMEOUT_S = 2147483;
const SKILL_FILE = /(?:^|[\\/])skills[\\/]([a-z0-9][a-z0-9_-]*)[\\/]SKILL\.md$/;

/** Walk up from this file until the harness root that carries the guard. */
function guardPath(relative: string = GUARD_RELATIVE): string | null {
	try {
		let dir = dirname(realpathSync(fileURLToPath(import.meta.url)));
		for (let i = 0; i < 6; i += 1) {
			const candidate = join(dir, relative);
			if (existsSync(candidate)) return candidate;
			const parent = dirname(dir);
			if (parent === dir) break;
			dir = parent;
		}
	} catch {
		/* fall through to fail-open */
	}
	return null;
}

/** The default bash timeout in seconds: the environment override when valid, else 600. */
function defaultBashTimeout(): number {
	const raw = process.env.IDH_PI_BASH_TIMEOUT_S;
	const value = raw === undefined || raw.trim() === "" ? Number.NaN : Number(raw);
	return Number.isFinite(value) && value > 0 && value <= MAX_BASH_TIMEOUT_S ? value : DEFAULT_BASH_TIMEOUT_S;
}

/** Seconds of slack the tool timeout keeps above an inline shell `timeout`, so the shell's own bound fires first. */
const INLINE_TIMEOUT_MARGIN_S = 5;
const CD_PREFIX = /^cd\s+[^\s'"$`;&|()]+\s*&&\s*/;
const DURATION_UNIT_S: Record<string, number> = { "": 1, s: 1, m: 60, h: 3600, d: 86400 };

/**
 * Seconds the command bounds itself to when it starts with `timeout [options] N[s|m|h|d]`
 * (ticket 1653), including a `-k DURATION` kill delay; otherwise null. Crude by design:
 * only the leading form, after any `cd DIR &&` prefix and `(`, is read (no `env`, `sudo`, pipes, or `bash -c`).
 */
function inlineTimeoutSeconds(command: string): number | null {
	const durationS = (token: string): number | null => {
		const m = /^(\d+(?:\.\d+)?)([smhd]?)$/.exec(token);
		return m ? Number(m[1]) * DURATION_UNIT_S[m[2]] : null;
	};
	// Strip leading `cd <one word> &&` segments and an opening `(` (the replay's real shape).
	let rest = command.trim();
	for (let m = CD_PREFIX.exec(rest); m !== null; m = CD_PREFIX.exec(rest)) rest = rest.slice(m[0].length);
	const tokens = rest.replace(/^\(\s*/, "").split(/\s+/);
	if (tokens[0] !== "timeout") return null;
	let extra = 0;
	let i = 1;
	for (; i < tokens.length && tokens[i].startsWith("-"); i++) {
		const opt = tokens[i];
		if (opt === "-k" || opt === "--kill-after" || opt === "-s" || opt === "--signal") {
			const value = tokens[++i];
			if (value === undefined) return null;
			if (opt === "-k" || opt === "--kill-after") extra = durationS(value) ?? 0;
		} else if (opt.startsWith("--kill-after=")) {
			extra = durationS(opt.slice("--kill-after=".length)) ?? 0;
		} else if (opt.startsWith("-k") && opt.length > 2 && !opt.startsWith("--")) {
			extra = durationS(opt.slice(2)) ?? 0;
		}
	}
	const bound = tokens[i] === undefined ? null : durationS(tokens[i]);
	return bound === null || bound <= 0 ? null : bound + extra;
}

export default function (pi: ExtensionAPI): void {
	/** Bash calls whose timeout this extension set, id -> seconds. */
	const defaulted = new Map<string, number>();

	pi.on("session_start", async (event) => {
		// "reload", "resume" and "fork" keep the context the model already has.
		if (event.reason !== "startup" && event.reason !== "new") return;
		const script = guardPath(ON_START_RELATIVE);
		if (!script) return;
		try {
			const env = { ...process.env };
			delete env.CLAUDE_PROJECT_DIR;
			const result = spawnSync("bash", [script], {
				cwd: process.cwd(),
				env,
				timeout: ON_START_TIMEOUT_MS,
				encoding: "utf8" as const,
				stdio: ["ignore", "pipe", "ignore"],
			});
			const text = typeof result.stdout === "string" ? result.stdout.trim() : "";
			if (result.error || result.status !== 0 || !text) return;
			pi.sendMessage(
				{ customType: "idh-session-start", content: text, display: false },
				{ deliverAs: "nextTurn" },
			);
		} catch {
			/* fail-open */
		}
	});

	/** Run a context hook script on a payload; its additionalContext, or "" on any failure. */
	function hookContext(command: string, args: string[], payload: object, timeout: number): string {
		try {
			const result = spawnSync(command, args, {
				input: JSON.stringify(payload),
				timeout,
				encoding: "utf8" as const,
				stdio: ["pipe", "pipe", "ignore"],
			});
			if (result.error || result.status !== 0 || !result.stdout) return "";
			const text = JSON.parse(result.stdout)?.hookSpecificOutput?.additionalContext;
			return typeof text === "string" ? text : "";
		} catch {
			return ""; /* fail-open */
		}
	}

	pi.on("tool_result", async (event, ctx) => {
		// A failed call still touched its files: only the case notes need a clean read.
		try {
			const notes: string[] = [];
			const session_id = ctx.sessionManager.getSessionId();
			const cwd = ctx.sessionManager.getCwd();
			const path = (event.input as { path?: unknown }).path;
			const match = event.toolName === "read" && !event.isError && typeof path === "string" ? SKILL_FILE.exec(path) : null;
			const caseNotes = match ? guardPath(CASE_NOTES_RELATIVE) : null;
			if (match && caseNotes) {
				notes.push(hookContext("bash", [caseNotes], {
					hook_event_name: "PostToolUse",
					session_id,
					cwd,
					tool_name: "Skill",
					tool_input: { skill: match[1] },
				}, CASE_NOTES_TIMEOUT_MS));
			}
			const rules = RULES_TOOLS.has(event.toolName) ? guardPath(RULES_RELATIVE) : null;
			if (rules) {
				notes.push(hookContext("python3", [rules], {
					hook_event_name: "PostToolUse",
					session_id,
					cwd,
					tool_name: event.toolName,
					tool_input: event.input,
				}, RULES_TIMEOUT_MS));
			}
			const seconds = defaulted.get(event.toolCallId);
			if (seconds !== undefined) {
				defaulted.delete(event.toolCallId);
				const text = event.content.map((c) => (c.type === "text" ? c.text : "")).join("");
				if (event.isError && text.includes(`Command timed out after ${seconds} seconds`)) {
					notes.push(
						`The harness default bash timeout (${seconds} s) stopped this command; the call set no timeout. ` +
						"Pass `timeout: N` (seconds) to allow longer. For a long run such as a gate or a full test suite, " +
						"start it detached with its log and exit code in a file, then poll with bounded waits, " +
						"rather than raising the inline timeout.",
					);
				}
			}
			const extra = notes.filter((n) => n);
			if (!extra.length) return undefined;
			return {
				content: [...event.content, ...extra.map((text) => ({ type: "text" as const, text: "\n\n" + text }))],
			};
		} catch {
			return undefined; /* fail-open */
		}
	});

	pi.on("tool_call", async (event) => {
		if (event.toolName !== "bash") return undefined;
		const input = event.input as { command?: unknown; timeout?: unknown };
		if (input.timeout === undefined || input.timeout === null) {
			const seconds = defaultBashTimeout();
			const inline = typeof input.command === "string" ? inlineTimeoutSeconds(input.command) : null;
			const wanted = inline === null ? 0 : Math.ceil(inline) + INLINE_TIMEOUT_MARGIN_S;
			if (wanted > seconds) {
				// The command carries its own longer bound: the default must not cut it.
				// No note: a timeout error here is the agent's own bound, not the default.
				input.timeout = Math.min(wanted, MAX_BASH_TIMEOUT_S);
			} else {
				input.timeout = seconds;
				defaulted.set(event.toolCallId, seconds);
			}
		}
		const command = input.command;
		if (typeof command !== "string" || !command.includes("--hard")) {
			return undefined;
		}

		const guard = guardPath();
		if (!guard) return undefined;

		let result: ReturnType<typeof spawnSync>;
		try {
			result = spawnSync("bash", [guard], {
				input: JSON.stringify({
					tool_input: { command },
					cwd: process.cwd(),
				}),
				timeout: GUARD_TIMEOUT_MS,
				encoding: "utf8" as const,
				stdio: ["pipe", "pipe", "pipe"],
			});
		} catch {
			return undefined; // fail-open, like the guard
		}
		if (result.error || result.signal || result.status === null) {
			return undefined; // infra failure: the guard never decided
		}
		if (result.status === 2) {
			return {
				block: true,
				reason: (result.stderr ?? "").trim() ||
					"BLOCKED: git reset --hard would discard uncommitted changes to tracked files.",
			};
		}
		return undefined; // 0 (allow) and any other status: the guard allows
	});
}
