import { useEffect, useState } from "react";
import { getReport, getSession, getTask, listTasks, sendChat } from "./api";
import ChatPanel from "./components/ChatPanel";
import InspectorPanel from "./components/InspectorPanel";
import TaskSidebar from "./components/TaskSidebar";
import type { ChatMessage, ResearchTaskState, TaskSummary } from "./types";

export default function App() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [tasks, setTasks] = useState<TaskSummary[]>([]);
  const [activeTaskId, setActiveTaskId] = useState<string | null>(null);
  const [activeTask, setActiveTask] = useState<ResearchTaskState | null>(null);
  const [report, setReport] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function refresh(taskId = activeTaskId) {
    const nextTasks = await listTasks();
    setTasks(nextTasks);
    const resolvedTaskId = taskId ?? nextTasks[0]?.task_id ?? null;
    setActiveTaskId(resolvedTaskId);
    if (!resolvedTaskId) {
      setActiveTask(null);
      setReport("");
      return;
    }
    const [task, reportResult] = await Promise.all([
      getTask(resolvedTaskId),
      getReport(resolvedTaskId)
    ]);
    setActiveTask(task);
    setReport(reportResult.content);
  }

  async function handleSend(message: string) {
    setBusy(true);
    setError(null);
    setMessages((current) => [...current, { role: "user", content: message }]);
    try {
      const response = await sendChat(message);
      const nextTaskId = response.active_task_id ?? activeTaskId;
      setMessages((current) => [...current, { role: "assistant", content: response.answer }]);
      await refresh(nextTaskId);
      if (nextTaskId && looksLikeReportRequest(message)) {
        const reportResult = await getReport(nextTaskId);
        if (reportResult.content.trim()) {
          setMessages((current) => [
            ...current,
            { role: "assistant", content: `Generated report:\n\n${reportResult.content}` }
          ]);
        }
      }
    } catch (err) {
      const text = err instanceof Error ? err.message : "Unknown error";
      setError(text);
      setMessages((current) => [...current, { role: "assistant", content: text }]);
    } finally {
      setBusy(false);
    }
  }

  async function handleSelectTask(taskId: string) {
    await refresh(taskId);
  }

  useEffect(() => {
    Promise.all([getSession(), refresh()])
      .then(([session]) => setMessages(session.messages))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load session"));
  }, []);

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <h1>ResearchFlow Agent</h1>
          <p>Multi-source research workspace</p>
        </div>
        <div className="runtime-pill">local / web-default</div>
      </header>
      {error && <div className="error-strip">{error}</div>}
      <main className="workspace">
        <TaskSidebar
          tasks={tasks}
          activeTaskId={activeTaskId}
          activeTask={activeTask}
          onSelectTask={handleSelectTask}
        />
        <ChatPanel messages={messages} busy={busy} onSend={handleSend} />
        <InspectorPanel task={activeTask} report={report} />
      </main>
    </div>
  );
}

function looksLikeReportRequest(message: string): boolean {
  const lowered = message.toLowerCase();
  return (
    lowered.includes("report") ||
    lowered.includes("generate") ||
    lowered.includes("save") ||
    message.includes("报告") ||
    message.includes("生成") ||
    message.includes("保存")
  );
}
