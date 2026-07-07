import { CheckCircle2, FileText, Search } from "lucide-react";
import type { ResearchTaskState, TaskSummary } from "../types";

type Props = {
  tasks: TaskSummary[];
  activeTaskId: string | null;
  activeTask: ResearchTaskState | null;
  onSelectTask: (taskId: string) => void;
};

export default function TaskSidebar({ tasks, activeTaskId, activeTask, onSelectTask }: Props) {
  return (
    <aside className="task-sidebar">
      <section className="panel-section">
        <h2>Current Task</h2>
        {activeTask ? (
          <div className="current-task">
            <div className="task-title">{activeTask.topic}</div>
            <div className="task-meta">{activeTask.current_step}</div>
            <div className="metric-grid">
              <span><Search size={15} /> {activeTask.source_insights.length}</span>
              <span><CheckCircle2 size={15} /> {activeTask.source_evaluations.length}</span>
              <span><FileText size={15} /> {activeTask.report_path ? "saved" : "draft"}</span>
            </div>
          </div>
        ) : (
          <p className="muted">No active research task.</p>
        )}
      </section>

      <section className="panel-section task-list">
        <h2>Tasks</h2>
        {tasks.length === 0 && <p className="muted">No saved tasks yet.</p>}
        {tasks.map((task) => (
          <button
            key={task.task_id}
            className={task.task_id === activeTaskId ? "task-item active" : "task-item"}
            type="button"
            onClick={() => onSelectTask(task.task_id)}
          >
            <span>{task.topic}</span>
            <small>{task.source_count} sources · {task.evaluation_count} evals</small>
          </button>
        ))}
      </section>
    </aside>
  );
}
