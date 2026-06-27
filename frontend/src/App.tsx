import { FormEvent, useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity,
  ArrowUp,
  FileText,
  History,
  MessageSquarePlus,
  Network,
  PanelRight,
  Search,
  Trash2,
  X,
} from 'lucide-react';
import { createSession, deleteSession, getGraphOverview, getSessionMessages, listSessions, streamQuestion } from './api';
import { KnowledgeGraph } from './KnowledgeGraph';
import type { AskResponse, ChatMessage, ChatSession } from './types';
import './styles.css';

const examples = [
  '百日咳患儿出现痉挛性咳嗽和低热时，应该关注哪些症状和检查？',
  '百日咳需要做哪些检查，哪些检查更能帮助确认感染？',
  '百日咳推荐药和常用药分别有哪些，回答时按类别整理。',
  '百日咳不能吃什么，可以吃什么，饮食建议分开列出。',
  '咳嗽、低热、胸闷同时出现，知识图谱里可能关联哪些疾病？',
  '呼吸困难、紫绀、胸痛可能关联哪些呼吸系统疾病？',
  '肺炎患者需要做哪些检查，常见推荐药有哪些？',
  '苯中毒的症状、检查和治疗方式分别是什么？',
  '肺气肿常见症状是什么，应该挂什么科？',
  '喘息样支气管炎有哪些症状和推荐检查？',
  '百日咳有哪些并发症，出现并发症时需要注意什么？',
  '百日咳适合吃哪些食物，不适合吃哪些食物？',
  '如果小儿出现痉挛性咳嗽和惊厥，图谱里有哪些疾病相关？',
  '呼吸内科相关疾病有哪些常见检查？',
  '百日咳的治疗方式、推荐药物和就诊科室是什么？',
  '大叶性肺炎有什么症状，需要做哪些检查？',
  '二硫化碳中毒有哪些症状和常见治疗方式？',
  '胸部CT检查在图谱中关联了哪些疾病？',
  '红霉素肠溶片在图谱中关联哪些疾病？',
  '血常规可以用于哪些疾病的检查？',
  '出现咳嗽伴哮鸣音时，可能和哪些疾病相关？',
  '成人呼吸窘迫综合征的检查和治疗方式是什么？',
  '肺泡蛋白质沉积症的症状、检查和治疗方式是什么？',
  '如果图谱没有命中某个罕见问题，请用模型回答并标注来源。',
  '百日咳和肺炎在症状与检查上有什么区别？',
  '请从知识图谱角度总结百日咳的核心诊疗路径。',
  '哪些疾病与呼吸道传播相关？',
  '哪些疾病可能伴随肺不张？',
  '请解释百日咳相关药物和检查结果的证据来源。',
  '根据当前上下文继续回答：它还需要注意哪些饮食禁忌？',
];

const emptyGraph = { nodes: [], edges: [] };

export default function App() {
  const [question, setQuestion] = useState('');
  const [response, setResponse] = useState<AskResponse | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [memory, setMemory] = useState('');
  const [streamingAnswer, setStreamingAnswer] = useState('');
  const [structuredAnswer, setStructuredAnswer] = useState<AskResponse['answer_structured'] | null>(null);
  const [overviewGraph, setOverviewGraph] = useState(emptyGraph);
  const [promptOffset, setPromptOffset] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [mobilePanel, setMobilePanel] = useState<'history' | 'inspector' | null>(null);
  const feedRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    void refreshSessions();
    void loadOverviewGraph();
  }, []);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setPromptOffset((value) => (value + 4) % examples.length);
    }, 6500);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    feedRef.current?.scrollTo({ top: feedRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages, streamingAnswer]);

  async function refreshSessions() {
    const data = await listSessions();
    setSessions(data);
  }

  async function loadOverviewGraph() {
    const data = await getGraphOverview();
    setOverviewGraph(data);
  }

  async function startNewSession() {
    const created = await createSession();
    setMobilePanel(null);
    setSessionId(created.id);
    setMessages([]);
    setResponse(null);
    setMemory('');
    setStreamingAnswer('');
    setStructuredAnswer(null);
    await refreshSessions();
  }

  async function loadSession(id: string) {
    setMobilePanel(null);
    setSessionId(id);
    const data = await getSessionMessages(id);
    setMessages(data.messages);
    setMemory(data.memory);
    setStreamingAnswer('');
    setStructuredAnswer(null);
    const lastStructured = [...data.messages].reverse().find((message) => message.structured_json);
    if (lastStructured?.structured_json) {
      const structured = JSON.parse(lastStructured.structured_json);
      setResponse({
        question: '',
        intent: structured.intent,
        answer: lastStructured.content,
        result: structured.result,
        answer_structured: structured.answer_structured,
      });
      setStructuredAnswer(structured.answer_structured ?? null);
    }
  }

  async function removeSession(id: string) {
    await deleteSession(id);
    if (id === sessionId) {
      setSessionId(null);
      setMessages([]);
      setResponse(null);
      setMemory('');
      setStreamingAnswer('');
      setStructuredAnswer(null);
    }
    await refreshSessions();
  }

  async function ask(currentQuestion: string) {
    if (!currentQuestion || loading) return;

    setLoading(true);
    setError('');
    setQuestion('');
    setStreamingAnswer('');
    setStructuredAnswer(null);
    setMessages((items) => [...items, { role: 'user', content: currentQuestion }, { role: 'assistant', content: '' }]);

    let answer = '';
    let structured: Pick<AskResponse, 'intent' | 'result' | 'answer_structured'> | null = null;
    try {
      await streamQuestion(currentQuestion, sessionId, (eventData) => {
        if (eventData.type === 'session') {
          setSessionId(eventData.data.session_id);
          setMemory(eventData.data.memory);
        }
        if (eventData.type === 'structure') {
          structured = eventData.data;
          setResponse({
            question: currentQuestion,
            intent: eventData.data.intent,
            answer,
            result: eventData.data.result,
            answer_structured: eventData.data.answer_structured,
          });
          setStructuredAnswer(eventData.data.answer_structured ?? null);
        }
        if (eventData.type === 'answer') {
          setStructuredAnswer(eventData.data);
        }
        if (eventData.type === 'token') {
          answer += eventData.data.text;
          setStreamingAnswer(answer);
          setMessages((items) => {
            const next = [...items];
            next[next.length - 1] = { role: 'assistant', content: answer };
            return next;
          });
          if (structured) {
            setResponse({
              question: currentQuestion,
              intent: structured.intent,
              answer,
              result: structured.result,
              answer_structured: structured.answer_structured,
            });
          }
        }
        if (eventData.type === 'done') {
          setMemory(eventData.data.memory);
        }
      });
      await refreshSessions();
    } catch (err) {
      setError(err instanceof Error ? err.message : '请求失败');
      setMessages((items) => items.slice(0, -1));
    } finally {
      setLoading(false);
    }
  }

  async function submit(event?: FormEvent) {
    event?.preventDefault();
    const currentQuestion = question.trim();
    await ask(currentQuestion);
  }

  const displayedPrompts = useMemo(
    () => Array.from({ length: 4 }, (_, index) => examples[(promptOffset + index) % examples.length]),
    [promptOffset],
  );
  const graph = response?.result.graph ?? overviewGraph;
  const focusNodeIds = response?.result.graph.nodes.map((node) => node.id) ?? [];
  const stats = useMemo(() => {
    const labels = new Map<string, number>();
    for (const node of graph.nodes) labels.set(node.label, (labels.get(node.label) ?? 0) + 1);
    return Array.from(labels.entries());
  }, [graph.nodes]);

  return (
    <main className="app-shell">
      {mobilePanel && (
        <button
          className="mobile-backdrop"
          type="button"
          aria-label="关闭侧边面板"
          onClick={() => setMobilePanel(null)}
        />
      )}

      <aside
        id="conversation-history"
        className={mobilePanel === 'history' ? 'conversation-rail mobile-open' : 'conversation-rail'}
      >
        <button
          className="drawer-close"
          type="button"
          aria-label="关闭历史会话"
          onClick={() => setMobilePanel(null)}
        >
          <X size={18} />
        </button>
        <div className="rail-brand">
          <div className="rail-logo">
            <Network size={21} />
          </div>
          <div>
            <h1>MedGraph</h1>
            <p>clinical graph copilot</p>
          </div>
        </div>

        <button className="new-chat-button" type="button" onClick={startNewSession}>
          <MessageSquarePlus size={17} />
          新建对话
        </button>

        <div className="history-search">
          <Search size={14} />
          <span>历史会话</span>
        </div>

        <div className="session-list">
          {sessions.slice(0, 12).map((session) => (
            <div
              className={session.id === sessionId ? 'session-item active' : 'session-item'}
              key={session.id}
              title={displaySessionTitle(session.title)}
            >
              <button
                className="session-open"
                type="button"
                aria-label={`打开会话：${displaySessionTitle(session.title)}`}
                onClick={() => void loadSession(session.id)}
              >
                <strong>{displaySessionTitle(session.title)}</strong>
                <span>{session.last_message ? '已有回答记录' : '空会话'}</span>
              </button>
              <button
                className="session-delete"
                type="button"
                aria-label={`删除会话：${displaySessionTitle(session.title)}`}
                onClick={() => void removeSession(session.id)}
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))}
        </div>
      </aside>

      <section className="chat-stage">
        <header className="chat-header">
          <div className="chat-heading">
            <span>Structured Medical QA</span>
            <h2>{response?.result.title ?? '开始一次医药知识图谱对话'}</h2>
          </div>
          <div className="header-actions">
            <div className="mobile-panel-actions">
              <button
                type="button"
                aria-label="打开历史会话"
                aria-controls="conversation-history"
                aria-expanded={mobilePanel === 'history'}
                onClick={() => setMobilePanel('history')}
              >
                <History size={17} />
                <span>历史</span>
              </button>
              <button
                type="button"
                aria-label="打开图谱面板"
                aria-controls="graph-inspector"
                aria-expanded={mobilePanel === 'inspector'}
                onClick={() => setMobilePanel('inspector')}
              >
                <Network size={17} />
                <span>图谱</span>
              </button>
            </div>
            <div className="run-state">
              <Activity size={15} />
              {loading ? 'streaming' : 'ready'}
            </div>
          </div>
        </header>

        <div className="chat-feed" ref={feedRef}>
          {messages.length === 0 && (
            <div className="welcome-block">
              <div className="prompt-grid">
                {displayedPrompts.map((item) => (
                  <button key={item} type="button" onClick={() => void ask(item)}>
                    {item}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message, index) => (
            <article className={`chat-message ${message.role}`} key={`${message.role}-${index}`}>
              <div className="avatar">{message.role === 'user' ? 'U' : 'KG'}</div>
              <div className="bubble">
                <span>{message.role === 'user' ? '你' : '知识图谱助手'}</span>
                {message.role === 'assistant' ? (
                  <StructuredAnswerCard
                    structured={index === messages.length - 1 ? structuredAnswer : null}
                    fallback={message.content || (loading ? '正在检索图谱并生成回答...' : '')}
                  />
                ) : (
                  <p>{message.content}</p>
                )}
              </div>
            </article>
          ))}

          {error && <div className="chat-error">{error}</div>}
        </div>

        <form className="composer" onSubmit={submit}>
          <textarea
            aria-label="输入问题"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="继续追问，例如：这些检查分别有什么作用？"
            rows={1}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                void submit();
              }
            }}
          />
          <button type="submit" disabled={loading || !question.trim()} aria-label="发送问题">
            <ArrowUp size={18} />
          </button>
        </form>
      </section>

      <aside
        id="graph-inspector"
        className={mobilePanel === 'inspector' ? 'inspector mobile-open' : 'inspector'}
      >
        <div className="inspector-head">
          <div>
            <span>Graph Inspector</span>
            <strong>{graph.nodes.length} nodes / {graph.edges.length} edges</strong>
          </div>
          <div className="inspector-actions">
            <PanelRight size={18} />
            <button
              className="drawer-close"
              type="button"
              aria-label="关闭图谱面板"
              onClick={() => setMobilePanel(null)}
            >
              <X size={18} />
            </button>
          </div>
        </div>

        <section className="graph-sheet">
          <KnowledgeGraph nodes={graph.nodes} edges={graph.edges} focusNodeIds={focusNodeIds} />
        </section>

        <section className="structured-sheet">
          <div className="sheet-title">
            <FileText size={16} />
            <span>结构化输出</span>
          </div>
          <div className="intent-row">
            <span>Intent</span>
            <code>{response?.intent ?? 'none'}</code>
          </div>
          {structuredAnswer && (
            <div className="structured-answer">
              <h3>{structuredAnswer.summary}</h3>
              {structuredAnswer.findings.map((finding) => (
                <article key={finding.label}>
                  <span>{finding.label}</span>
                  <div>
                    {finding.items.slice(0, 10).map((item) => (
                      <em key={item}>{item}</em>
                    ))}
                  </div>
                </article>
              ))}
              {structuredAnswer.warnings.map((warning) => (
                <p key={warning}>{warning}</p>
              ))}
            </div>
          )}
          <div className="stat-grid">
            {stats.map(([label, count]) => (
              <div key={label}>
                <span>{label}</span>
                <strong>{count}</strong>
              </div>
            ))}
          </div>
          <div className="evidence-stack">
            {(response?.result.evidence ?? []).map((item) => (
              <article key={`${item.type}-${item.title}`}>
                <span>{item.type}</span>
                <h3>{item.title}</h3>
                <p>{item.text}</p>
              </article>
            ))}
          </div>
        </section>
      </aside>
    </main>
  );
}

function displaySessionTitle(title: string) {
  return title === '新的问答' ? '未命名对话' : title;
}

function StructuredAnswerCard({
  structured,
  fallback,
}: {
  structured: AskResponse['answer_structured'] | null;
  fallback: string;
}) {
  if (!structured) {
    return <p>{fallback}</p>;
  }
  return (
    <div className="answer-structured-card">
      <h3>{structured.summary}</h3>
      {structured.findings.map((finding) => (
        <section key={finding.label}>
          <strong>{finding.label}</strong>
          <div>
            {finding.items.slice(0, 12).map((item) => (
              <span key={item}>{item}</span>
            ))}
          </div>
        </section>
      ))}
      {structured.warnings.length > 0 && (
        <section className="warning-section">
          <strong>注意事项</strong>
          {structured.warnings.map((warning) => (
            <p key={warning}>{warning}</p>
          ))}
        </section>
      )}
    </div>
  );
}
