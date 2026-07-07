import { useState } from "react";
import type { ResearchTaskState } from "../types";
import MemoryPanel from "./MemoryPanel";
import ReportPanel from "./ReportPanel";
import SourcesPanel from "./SourcesPanel";
import TracePanel from "./TracePanel";

type Tab = "report" | "sources" | "memory" | "trace";

type Props = {
  task: ResearchTaskState | null;
  report: string;
};

export default function InspectorPanel({ task, report }: Props) {
  const [tab, setTab] = useState<Tab>("report");

  return (
    <aside className="inspector-panel">
      <nav className="tabs">
        {(["report", "sources", "memory", "trace"] as Tab[]).map((item) => (
          <button
            key={item}
            className={tab === item ? "tab active" : "tab"}
            type="button"
            onClick={() => setTab(item)}
          >
            {item}
          </button>
        ))}
      </nav>
      <div className="tab-body">
        {tab === "report" && <ReportPanel report={report} />}
        {tab === "sources" && <SourcesPanel task={task} />}
        {tab === "memory" && <MemoryPanel />}
        {tab === "trace" && <TracePanel task={task} />}
      </div>
    </aside>
  );
}
