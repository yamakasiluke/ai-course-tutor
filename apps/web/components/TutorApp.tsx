"use client";

import {
  Atom,
  BarChart3,
  BookOpen,
  Calculator,
  CheckCircle2,
  GraduationCap,
  Languages,
  Loader2,
  MessageSquareText,
  PencilLine,
  Send,
  ShieldCheck,
  Sparkles
} from "lucide-react";
import type { ComponentType, ReactNode } from "react";
import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import {
  ChatRequest,
  PracticeItem,
  ProgressSnapshot,
  Subject,
  TutorMode,
  TutorReply,
  apiBaseUrl,
  fetchPractice,
  fetchProgress
} from "@/lib/api";

type Message = {
  id: string;
  role: "student" | "tutor";
  text: string;
  reply?: TutorReply;
};

const subjects: Array<{ value: Subject; label: string; icon: ComponentType<{ size?: number }> }> = [
  { value: "math", label: "Math", icon: Calculator },
  { value: "science", label: "Science", icon: Atom },
  { value: "english", label: "English", icon: Languages },
  { value: "study_skills", label: "Study", icon: BookOpen }
];

const modes: Array<{ value: TutorMode; label: string; icon: ComponentType<{ size?: number }> }> = [
  { value: "learn", label: "Learn", icon: GraduationCap },
  { value: "hint", label: "Hint", icon: Sparkles },
  { value: "practice", label: "Practice", icon: PencilLine },
  { value: "grade", label: "Check", icon: CheckCircle2 }
];

const starterMessages = [
  "Explain fractions with one example.",
  "Give me a hint for this algebra question.",
  "Help me plan a 20 minute study session.",
  "Check my claim-evidence-reasoning paragraph."
];

export function TutorApp() {
  const [studentId] = useState("demo-student");
  const [sessionId] = useState(() => `session-${Math.random().toString(36).slice(2)}`);
  const [subject, setSubject] = useState<Subject>("math");
  const [mode, setMode] = useState<TutorMode>("learn");
  const [gradeLevel, setGradeLevel] = useState("high_school");
  const [locale, setLocale] = useState("en");
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "welcome",
      role: "tutor",
      text: "Tell me what you are learning. I will guide you one step at a time."
    }
  ]);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState<ProgressSnapshot | null>(null);
  const [practice, setPractice] = useState<PracticeItem[]>([]);
  const scrollRef = useRef<HTMLDivElement>(null);

  const tokenPercent = useMemo(() => {
    if (!progress || progress.daily_token_budget === 0) return 0;
    return Math.min(100, Math.round((progress.daily_tokens_used / progress.daily_token_budget) * 100));
  }, [progress]);

  useEffect(() => {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => undefined);
    }
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    fetchProgress(studentId).then(setProgress).catch(() => undefined);
  }, [studentId, messages.length]);

  async function sendMessage(text = input) {
    const trimmed = text.trim();
    if (!trimmed || isSending) return;
    setInput("");
    setError(null);
    setIsSending(true);

    const studentMessage: Message = {
      id: crypto.randomUUID(),
      role: "student",
      text: trimmed
    };
    const tutorId = crypto.randomUUID();
    setMessages((current) => [
      ...current,
      studentMessage,
      { id: tutorId, role: "tutor", text: "" }
    ]);

    const payload: ChatRequest = {
      student_id: studentId,
      session_id: sessionId,
      message: trimmed,
      subject,
      grade_level: gradeLevel,
      locale,
      mode
    };

    try {
      const response = await fetch(`${apiBaseUrl}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      if (!response.ok || !response.body) {
        throw new Error("The tutor API is not responding.");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let finalReply: TutorReply | undefined;

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() ?? "";

        for (const raw of events) {
          const event = parseSse(raw);
          if (!event) continue;
          if (event.name === "token") {
            const tokenText = typeof event.data.text === "string" ? event.data.text : "";
            setMessages((current) =>
              current.map((message) =>
                message.id === tutorId
                  ? { ...message, text: message.text + tokenText }
                  : message
              )
            );
          }
          if (event.name === "done") {
            finalReply = event.data as TutorReply;
          }
        }
      }

      if (finalReply) {
        setMessages((current) =>
          current.map((message) =>
            message.id === tutorId ? { ...message, text: finalReply.answer, reply: finalReply } : message
          )
        );
      }
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Something went wrong.");
      setMessages((current) =>
        current.map((message) =>
          message.id === tutorId
            ? {
                ...message,
                text: "I could not reach the tutor API. Start the backend, then send this again."
              }
            : message
        )
      );
    } finally {
      setIsSending(false);
    }
  }

  async function createPractice() {
    setError(null);
    try {
      const items = await fetchPractice({
        student_id: studentId,
        subject,
        skill: progress?.weak_skills[0]?.split(":")[1] ?? "current lesson",
        difficulty: "medium",
        count: 3
      });
      setPractice(items);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not create practice.");
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void sendMessage();
  }

  return (
    <main className="min-h-screen bg-paper text-ink">
      <div className="mx-auto grid min-h-screen w-full max-w-7xl grid-cols-1 gap-0 lg:grid-cols-[320px_1fr]">
        <aside className="border-b border-ink/10 bg-white/70 px-4 py-4 lg:border-b-0 lg:border-r lg:px-5 lg:py-6">
          <div className="flex items-center gap-3">
            <div className="grid size-11 shrink-0 place-items-center rounded-md bg-moss text-white">
              <GraduationCap size={25} />
            </div>
            <div>
              <h1 className="text-xl font-semibold leading-tight">AI Course Tutor</h1>
              <p className="text-sm text-ink/65">Core school help</p>
            </div>
          </div>

          <div className="mt-6 space-y-5">
            <ControlGroup label="Subject">
              <div className="grid grid-cols-2 gap-2">
                {subjects.map((item) => (
                  <SegmentButton
                    key={item.value}
                    active={subject === item.value}
                    label={item.label}
                    Icon={item.icon}
                    onClick={() => setSubject(item.value)}
                  />
                ))}
              </div>
            </ControlGroup>

            <ControlGroup label="Mode">
              <div className="grid grid-cols-2 gap-2">
                {modes.map((item) => (
                  <SegmentButton
                    key={item.value}
                    active={mode === item.value}
                    label={item.label}
                    Icon={item.icon}
                    onClick={() => setMode(item.value)}
                  />
                ))}
              </div>
            </ControlGroup>

            <div className="grid grid-cols-2 gap-3">
              <label className="block">
                <span className="mb-1 block text-xs font-semibold uppercase text-ink/55">Level</span>
                <select
                  value={gradeLevel}
                  onChange={(event) => setGradeLevel(event.target.value)}
                  className="h-10 w-full rounded-md border border-ink/15 bg-white px-3 text-sm"
                >
                  <option value="middle_school">Middle</option>
                  <option value="high_school">High</option>
                  <option value="exam_prep">Exam prep</option>
                </select>
              </label>
              <label className="block">
                <span className="mb-1 block text-xs font-semibold uppercase text-ink/55">Language</span>
                <select
                  value={locale}
                  onChange={(event) => setLocale(event.target.value)}
                  className="h-10 w-full rounded-md border border-ink/15 bg-white px-3 text-sm"
                >
                  <option value="en">English</option>
                  <option value="es">Spanish</option>
                  <option value="zh">Chinese</option>
                  <option value="hi">Hindi</option>
                </select>
              </label>
            </div>

            <section className="rounded-md border border-ink/10 bg-white p-4 shadow-soft">
              <div className="mb-3 flex items-center justify-between">
                <div className="flex items-center gap-2 text-sm font-semibold">
                  <BarChart3 size={18} />
                  Progress
                </div>
                <span className="text-xs text-ink/55">{progress?.messages ?? 0} turns</span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-ink/10">
                <div className="h-full bg-sky" style={{ width: `${tokenPercent}%` }} />
              </div>
              <div className="mt-3 space-y-2 text-sm text-ink/70">
                {(progress?.weak_skills ?? ["math:fractions", "english:claim-evidence"]).slice(0, 2).map((skill) => (
                  <div key={skill} className="flex items-center gap-2">
                    <ShieldCheck size={15} className="text-moss" />
                    <span className="truncate">{skill.replace(":", " / ")}</span>
                  </div>
                ))}
              </div>
            </section>

            <button
              type="button"
              onClick={() => void createPractice()}
              className="flex h-11 w-full items-center justify-center gap-2 rounded-md bg-coral px-4 text-sm font-semibold text-white shadow-soft transition hover:bg-coral/90"
              title="Create practice"
            >
              <PencilLine size={18} />
              Practice Set
            </button>
          </div>
        </aside>

        <section className="flex min-h-screen flex-col">
          <div
            ref={scrollRef}
            className="safe-scrollbar flex-1 overflow-y-auto px-4 py-5 sm:px-6 lg:px-8"
          >
            <div className="mx-auto flex max-w-3xl flex-col gap-4">
              {messages.map((message) => (
                <ChatBubble key={message.id} message={message} />
              ))}

              {practice.length > 0 && (
                <section className="rounded-md border border-ink/10 bg-white p-4 shadow-soft">
                  <div className="mb-3 flex items-center gap-2 font-semibold">
                    <PencilLine size={18} />
                    Practice
                  </div>
                  <div className="space-y-3">
                    {practice.map((item, index) => (
                      <article key={`${item.prompt}-${index}`} className="border-t border-ink/10 pt-3 first:border-t-0 first:pt-0">
                        <p className="font-medium">{item.prompt}</p>
                        <p className="mt-1 text-sm text-ink/65">{item.hint}</p>
                      </article>
                    ))}
                  </div>
                </section>
              )}
            </div>
          </div>

          <div className="border-t border-ink/10 bg-white/85 px-4 py-4 backdrop-blur sm:px-6 lg:px-8">
            <div className="mx-auto max-w-3xl">
              {error && (
                <div className="mb-3 rounded-md border border-coral/30 bg-coral/10 px-3 py-2 text-sm text-coral">
                  {error}
                </div>
              )}

              <div className="mb-3 flex gap-2 overflow-x-auto pb-1">
                {starterMessages.map((starter) => (
                  <button
                    key={starter}
                    type="button"
                    onClick={() => void sendMessage(starter)}
                    className="shrink-0 rounded-md border border-ink/10 bg-paper px-3 py-2 text-sm text-ink/75 transition hover:border-moss hover:text-moss"
                  >
                    {starter}
                  </button>
                ))}
              </div>

              <form onSubmit={handleSubmit} className="flex items-end gap-3">
                <label className="flex-1">
                  <span className="sr-only">Message</span>
                  <textarea
                    value={input}
                    onChange={(event) => setInput(event.target.value)}
                    placeholder="Ask for help, a hint, practice, or feedback..."
                    rows={2}
                    className="max-h-40 min-h-14 w-full resize-y rounded-md border border-ink/15 bg-white px-4 py-3 text-base leading-6 shadow-sm"
                  />
                </label>
                <button
                  type="submit"
                  disabled={isSending || !input.trim()}
                  className="grid size-14 shrink-0 place-items-center rounded-md bg-moss text-white shadow-soft transition hover:bg-moss/90 disabled:cursor-not-allowed disabled:bg-ink/25"
                  title="Send"
                >
                  {isSending ? <Loader2 className="animate-spin" size={22} /> : <Send size={22} />}
                </button>
              </form>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}

function ControlGroup({ label, children }: { label: string; children: ReactNode }) {
  return (
    <section>
      <h2 className="mb-2 text-xs font-semibold uppercase text-ink/55">{label}</h2>
      {children}
    </section>
  );
}

function SegmentButton({
  active,
  label,
  Icon,
  onClick
}: {
  active: boolean;
  label: string;
  Icon: ComponentType<{ size?: number }>;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      title={label}
      className={[
        "flex h-11 items-center justify-center gap-2 rounded-md border px-3 text-sm font-semibold transition",
        active ? "border-moss bg-moss text-white" : "border-ink/10 bg-white text-ink/70 hover:border-moss"
      ].join(" ")}
    >
      <Icon size={17} />
      <span>{label}</span>
    </button>
  );
}

function ChatBubble({ message }: { message: Message }) {
  const isTutor = message.role === "tutor";
  return (
    <article className={["flex", isTutor ? "justify-start" : "justify-end"].join(" ")}>
      <div
        className={[
          "max-w-[92%] rounded-md px-4 py-3 shadow-sm sm:max-w-[82%]",
          isTutor ? "border border-ink/10 bg-white" : "bg-sky text-white"
        ].join(" ")}
      >
        <div className="mb-1 flex items-center gap-2 text-xs font-semibold uppercase opacity-70">
          {isTutor ? <MessageSquareText size={14} /> : <GraduationCap size={14} />}
          {isTutor ? "Tutor" : "You"}
        </div>
        <p className="whitespace-pre-wrap break-words text-[15px] leading-6">{message.text || "..."}</p>
        {message.reply && (
          <div className="mt-3 border-t border-current/15 pt-2 text-xs opacity-75">
            {message.reply.provider.provider} / {message.reply.provider.model}
          </div>
        )}
      </div>
    </article>
  );
}

function parseSse(raw: string): { name: string; data: Record<string, unknown> } | null {
  const lines = raw.split("\n");
  const name = lines.find((line) => line.startsWith("event:"))?.replace("event:", "").trim();
  const data = lines
    .filter((line) => line.startsWith("data:"))
    .map((line) => line.replace("data:", "").trim())
    .join("\n");
  if (!name || !data) return null;
  try {
    return { name, data: JSON.parse(data) };
  } catch {
    return null;
  }
}
