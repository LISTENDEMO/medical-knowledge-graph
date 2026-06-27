import type { AskResponse, ChatMessage, ChatSession, GraphEdge, GraphNode, StreamEvent } from './types';

export async function askQuestion(question: string): Promise<AskResponse> {
  const response = await fetch('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  });
  if (!response.ok) {
    throw new Error(`请求失败：${response.status}`);
  }
  return response.json();
}

export async function listSessions(): Promise<ChatSession[]> {
  const response = await fetch('/api/sessions');
  if (!response.ok) throw new Error(`读取历史失败：${response.status}`);
  return response.json();
}

export async function createSession(): Promise<{ id: string }> {
  const response = await fetch('/api/sessions', { method: 'POST' });
  if (!response.ok) throw new Error(`创建会话失败：${response.status}`);
  return response.json();
}

export async function getSessionMessages(sessionId: string): Promise<{ memory: string; messages: ChatMessage[] }> {
  const response = await fetch(`/api/sessions/${sessionId}/messages`);
  if (!response.ok) throw new Error(`读取消息失败：${response.status}`);
  return response.json();
}

export async function deleteSession(sessionId: string): Promise<void> {
  const response = await fetch(`/api/sessions/${sessionId}`, { method: 'DELETE' });
  if (!response.ok) throw new Error(`删除会话失败：${response.status}`);
}

export async function getGraphOverview(): Promise<{ nodes: GraphNode[]; edges: GraphEdge[] }> {
  const response = await fetch('/api/graph/overview');
  if (!response.ok) throw new Error(`读取图谱概览失败：${response.status}`);
  return response.json();
}

export async function streamQuestion(
  question: string,
  sessionId: string | null,
  onEvent: (event: StreamEvent) => void,
): Promise<void> {
  const response = await fetch('/api/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, session_id: sessionId }),
  });
  if (!response.ok || !response.body) {
    throw new Error(`流式请求失败：${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split('\n\n');
    buffer = events.pop() ?? '';
    for (const eventText of events) {
      const parsed = parseSseEvent(eventText);
      if (parsed) onEvent(parsed);
    }
  }
}

function parseSseEvent(text: string): StreamEvent | null {
  const lines = text.split('\n');
  const eventLine = lines.find((line) => line.startsWith('event: '));
  const dataLine = lines.find((line) => line.startsWith('data: '));
  if (!eventLine || !dataLine) return null;
  const type = eventLine.replace('event: ', '') as StreamEvent['type'];
  const data = JSON.parse(dataLine.replace('data: ', ''));
  return { type, data } as StreamEvent;
}
