import type { ChatMessage, MemoryResult, ResearchTaskState, TaskSummary } from "./types";

const userId = "local";
const sessionId = "web-default";

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options?.headers ?? {}) },
    ...options
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || response.statusText);
  }
  return response.json() as Promise<T>;
}

export async function sendChat(message: string): Promise<{
  answer: string;
  active_task_id?: string | null;
  stop_reason: string;
}> {
  return request("/api/chat", {
    method: "POST",
    body: JSON.stringify({ message, user_id: userId, session_id: sessionId })
  });
}

export async function listTasks(): Promise<TaskSummary[]> {
  return request(`/api/tasks?user_id=${encodeURIComponent(userId)}`);
}

export async function getSession(): Promise<{ messages: ChatMessage[] }> {
  return request(
    `/api/session?user_id=${encodeURIComponent(userId)}&session_id=${encodeURIComponent(sessionId)}`
  );
}

export async function getTask(taskId: string): Promise<ResearchTaskState> {
  return request(`/api/tasks/${encodeURIComponent(taskId)}?user_id=${encodeURIComponent(userId)}`);
}

export async function activateTask(taskId: string): Promise<void> {
  await request(`/api/tasks/${encodeURIComponent(taskId)}/activate`, {
    method: "POST",
    body: JSON.stringify({ user_id: userId, session_id: sessionId })
  });
}

export async function getReport(taskId: string): Promise<{ content: string; report_path?: string | null }> {
  return request(`/api/tasks/${encodeURIComponent(taskId)}/report?user_id=${encodeURIComponent(userId)}`);
}

export async function searchMemory(query: string): Promise<{ results: MemoryResult[] }> {
  return request("/api/memory/search", {
    method: "POST",
    body: JSON.stringify({ query, user_id: userId, limit: 6 })
  });
}

export async function getMemory(sourcePath: string, fromLine: number, lines = 40): Promise<{ content: string }> {
  return request("/api/memory/get", {
    method: "POST",
    body: JSON.stringify({
      source_path: sourcePath,
      from_line: fromLine,
      lines,
      user_id: userId
    })
  });
}
