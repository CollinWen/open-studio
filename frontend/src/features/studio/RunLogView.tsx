/**
 * RunLogView: a run's log, what its sandbox has printed so far: what the
 * assistant said, each tool it used and how that went. While the run is going
 * it's asked for again every few seconds and follows the newest line, unless
 * you've scrolled up to read. A run whose harness keeps no log (one run by
 * hand, outside the sandbox image) says so.
 *
 * Used by RunDetail, only while its address ends in #log. The lines are written by sandbox/bin/studio-log.
 * Looks: .run-log in styles/assistants.css.
 */

import { useEffect, useLayoutEffect, useRef, useState, type RefObject } from "react";
import { useLocation } from "react-router-dom";
import { fetchRunLog } from "../../api/runsApi";
import { CopyButton } from "../../components/CopyButton";
import type { Run, RunLog } from "../../types/run";
import { isGoing } from "../entries/runPhase";

const ASK_EVERY = 3000;
// How near its end, in pixels, still counts as following along.
const NEAR_END = 40;

export function RunLogView({ run }: { run: Run }) {
  const [log, setLog] = useState<RunLog | null>(null);
  const box = useRef<HTMLPreElement>(null);
  const following = useRef(true);
  const going = isGoing(run);

  useEffect(() => {
    let current = true;
    const ask = () => {
      if (!document.hidden)
        fetchRunLog(run.id)
          .then((found) => current && setLog(found))
          .catch(console.error);
    };
    ask();
    const timer = going ? window.setInterval(ask, ASK_EVERY) : undefined;
    return () => {
      current = false;
      window.clearInterval(timer);
    };
  }, [run.id, going]);

  useLayoutEffect(() => {
    if (following.current && box.current) box.current.scrollTop = box.current.scrollHeight;
  }, [log?.text]);

  // Linked to as #log (from the runs list): once it's in, bring it into view.
  const { hash } = useLocation();
  const arrived = log !== null;
  useEffect(() => {
    if (hash === "#log" && arrived) document.getElementById("log")?.scrollIntoView();
  }, [hash, arrived]);

  return (
    <div id="log" className="run-log-view">
      {log && (log.text ? <LogText log={log} box={box} following={following} /> : <p className="quiet">{describeNoLog(run)}</p>)}
    </div>
  );
}

interface LogTextProps {
  log: RunLog;
  box: RefObject<HTMLPreElement | null>;
  /** Whether the newest line is in view, so new ones should be too. */
  following: RefObject<boolean>;
}

function LogText({ log, box, following }: LogTextProps) {
  return (
    <>
      <p className="word-list">
        <CopyButton text={log.text} />
        <span className="quiet">times in UTC{log.trimmed && ", older lines dropped"}</span>
      </p>
      <pre
        ref={box}
        className="run-log"
        tabIndex={0}
        aria-label="Log"
        onScroll={({ currentTarget: { scrollHeight, scrollTop, clientHeight } }) => {
          following.current = scrollHeight - scrollTop - clientHeight < NEAR_END;
        }}
      >
        {log.text}
      </pre>
    </>
  );
}

function describeNoLog(run: Run): string {
  if (run.launched_on.startsWith("failed")) return "No log: its sandbox couldn't be started (see Sandbox above).";
  if (isGoing(run) && run.launched_on) return "Nothing yet: lines show here within seconds of its sandbox starting.";
  return "No log: only runs in the studio's sandbox image send one.";
}
