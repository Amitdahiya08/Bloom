import { useEffect, useRef, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ArrowRight, BookOpen, Check, CheckCircle2, Clock, Hammer, NotebookPen, Sparkles, X } from "lucide-react";
import { api, normaliseQuizState, post, stagePath, type QuizAnswerState, type QuizResponse, type StageDetail, type StepKey } from "../api.ts";
import { useReward } from "../rewards.tsx";
import { Markdown } from "../components/Markdown.tsx";
import { BuildWithAI, Checklist, CommandHelpers, HintLadder } from "../components/Build.tsx";
import { RunPanel } from "../components/RunPanel.tsx";
import { Crumbs, ErrorState, Loading } from "../components/ui.tsx";
import { Flower } from "../components/Art.tsx";

type Step = "learn" | "quiz" | "build" | "recall";
const STEPS: { key: Step; api: StepKey; label: string; icon: typeof BookOpen }[] = [
  { key: "learn", api: "lesson", label: "Learn", icon: BookOpen },
  { key: "quiz", api: "quiz", label: "Quiz", icon: Sparkles },
  { key: "build", api: "build", label: "Build", icon: Hammer },
  { key: "recall", api: "recall", label: "Recall", icon: NotebookPen },
];

function Stepper({ step, status, onPick }: { step: Step; status: StageDetail["status"]; onPick: (s: Step) => void }) {
  return (
    <ol className="card flex items-center gap-1 p-1.5 sm:gap-2 sm:p-2" aria-label="Stage steps">
      {STEPS.map((s, i) => {
        const done = status[s.api] === "done";
        const active = s.key === step;
        return (
          <li key={s.key} className="flex flex-1 items-center gap-1 sm:gap-2">
            <button
              onClick={() => onPick(s.key)}
              aria-current={active ? "step" : undefined}
              aria-label={`${s.label}${done ? " (done)" : ""}`}
              className={`flex w-full items-center justify-center gap-1.5 rounded-2xl px-2 py-2 text-sm font-bold transition sm:justify-start sm:px-3 ${active ? "bg-gradient-to-r from-rose-500 to-rose-400 text-white shadow-md" : done ? "text-mint-600 hover:bg-mint-100/60 dark:text-mint-400 dark:hover:bg-plum-800" : "text-plum-500 hover:bg-blush-100 dark:text-plum-400 dark:hover:bg-plum-800"}`}
            >
              <span className={`grid size-6 shrink-0 place-items-center rounded-full text-xs ${active ? "bg-white/25" : done ? "bg-mint-400 text-white" : "bg-blush-100 dark:bg-plum-800"}`}>{done ? <Check size={13} strokeWidth={3} /> : i + 1}</span>
              <span className={active ? "" : "hidden sm:inline"}>{s.label}</span>
            </button>
            {i < STEPS.length - 1 && <span className={`hidden h-0.5 w-4 shrink-0 rounded sm:block ${done ? "bg-mint-400" : "bg-blush-200 dark:bg-plum-700"}`} />}
          </li>
        );
      })}
    </ol>
  );
}

function defaultStep(s: StageDetail): Step {
  return STEPS.find((x) => s.status[x.api] !== "done")?.key ?? "recall";
}

export function StagePage() {
  const { slug = "", stage = "" } = useParams();
  const [params, setParams] = useSearchParams();
  const q = useQuery({ queryKey: ["stage", slug, stage], queryFn: () => api<StageDetail>(`/projects/${slug}/stages/${stage}`) });
  const s = q.data;
  const step = (params.get("step") as Step | null) ?? (s ? defaultStep(s) : "learn");
  const go = (to: Step) => {
    setParams({ step: to }, { replace: false });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };
  if (q.isLoading) return <Loading what="Opening the stage" />;
  if (q.error) return <ErrorState error={q.error} retry={() => void q.refetch()} />;
  if (!s) return null;
  const projectName = s.project?.name ?? slug.replace(/-/g, " ");

  return (
    <div className="space-y-5">
      <Crumbs items={[{ to: "/journey", label: "Journey" }, { to: `/projects/${slug}`, label: projectName }, { label: s.name }]} />
      <div>
        <p className="eyebrow">{projectName}</p>
        <h1 className="text-3xl font-bold sm:text-4xl">{s.name}</h1>
      </div>
      <div className="sticky top-[var(--header-h,57px)] z-20 -mx-1 px-1 py-1">
        <Stepper step={step} status={s.status} onPick={go} />
      </div>
      {step === "learn" && <Learn s={s} project={slug} onNext={() => go("quiz")} />}
      {step === "quiz" && <Quiz s={s} project={slug} onNext={() => go("build")} />}
      {step === "build" && <Build s={s} project={slug} onRecall={() => go("recall")} />}
      {step === "recall" && <Recall s={s} project={slug} />}
    </div>
  );
}

function NextStageButton({ s, project, className = "" }: { s: StageDetail; project: string; className?: string }) {
  if (s.next && !s.next.locked)
    return (
      <Link to={stagePath(s.next.project ?? project, s.next.slug, "learn")} className={`btn-primary px-6 py-3 text-base ${className}`}>
        Next stage: {s.next.name} <ArrowRight size={18} />
      </Link>
    );
  return (
    <Link to={`/projects/${project}`} className={`btn-primary px-6 py-3 text-base ${className}`}>
      See {s.project?.name ?? "your project"} bloom <ArrowRight size={18} />
    </Link>
  );
}

function Learn({ s, project, onNext }: { s: StageDetail; project: string; onNext: () => void }) {
  const celebrate = useReward();
  const btn = useRef<HTMLButtonElement>(null);
  const done = s.status.lesson === "done";
  const m = useMutation({
    mutationFn: () => post<unknown>(`/projects/${project}/stages/${s.slug}/lesson-done`),
    onSuccess: (r) => {
      celebrate(r, btn.current);
      window.setTimeout(onNext, 600);
    },
  });
  return (
    <article className="card p-5 sm:p-9">
      <div className="mb-6 flex flex-wrap items-center gap-3 border-b border-blush-200 pb-5 dark:border-plum-800">
        <span className="chip bg-blush-100 text-rose-600 dark:bg-plum-800 dark:text-rose-300">
          <Clock size={12} /> {s.lesson.minutes} min read
        </span>
        <p className="muted w-full text-lg">{s.lesson.summary}</p>
      </div>
      <Markdown md={s.lesson.md} />
      <div className="mt-10 flex flex-wrap items-center justify-between gap-3 rounded-3xl bg-gradient-to-r from-blush-100 to-lav-100 p-5 dark:from-plum-800 dark:to-plum-850">
        <p className="font-display text-lg font-bold">{done ? "You have read this one ♡" : "Finished reading?"}</p>
        {done ? (
          <button className="btn-primary px-6 py-3 text-base" onClick={onNext}>
            On to the quiz <ArrowRight size={18} />
          </button>
        ) : (
          <button ref={btn} className="btn-primary px-6 py-3 text-base" onClick={() => m.mutate()} disabled={m.isPending}>
            <Check size={18} /> I've read it
          </button>
        )}
      </div>
    </article>
  );
}

function QuizCard({ i, q, state, onAnswer, onRetry, pending }: { i: number; q: StageDetail["quiz"][number]; state: QuizAnswerState | null; onAnswer: (opt: number, el: HTMLElement) => void; onRetry: () => void; pending: boolean }) {
  const right = state ? (state.right ?? (state.correct ? state.answer : undefined)) : undefined;
  return (
    <div className="card p-5 sm:p-6">
      <p className="eyebrow">Question {i + 1}</p>
      <p className="mt-1 font-display text-lg font-bold" data-ask-ai>
        {q.q}
      </p>
      <div className="mt-4 grid gap-2">
        {q.options.map((o, k) => {
          const chosen = state?.answer === k;
          const isRight = right === k;
          const cls = !state
            ? "border-blush-200 bg-white hover:border-rose-300 hover:bg-blush-50 dark:border-plum-700 dark:bg-plum-900 dark:hover:bg-plum-800"
            : isRight
              ? "border-mint-400 bg-mint-100/80 dark:bg-mint-400/15"
              : chosen
                ? "border-peach-400 bg-peach-100 dark:bg-peach-400/10"
                : "border-blush-100 opacity-60 dark:border-plum-800";
          return (
            <button
              key={k}
              disabled={!!state || pending}
              onClick={(e) => onAnswer(k, e.currentTarget)}
              className={`flex items-center gap-3 rounded-2xl border-2 px-4 py-3 text-left transition disabled:cursor-default ${cls}`}
            >
              <span className={`grid size-7 shrink-0 place-items-center rounded-full text-xs font-bold ${isRight && state ? "bg-mint-400 text-white" : chosen ? "bg-peach-400 text-white" : "bg-blush-100 text-rose-600 dark:bg-plum-800 dark:text-rose-300"}`}>
                {isRight && state ? <Check size={14} strokeWidth={3} /> : chosen ? <X size={14} strokeWidth={3} /> : String.fromCharCode(65 + k)}
              </span>
              {o}
            </button>
          );
        })}
      </div>
      {state && (
        <div className={`animate-rise mt-4 rounded-2xl p-4 text-sm ${state.correct ? "bg-mint-100/70 dark:bg-mint-400/10" : "bg-peach-100/80 dark:bg-peach-400/10"}`}>
          <p className="font-bold">{state.correct ? "Yes! Exactly right." : "Not quite, and that is how learning sticks."}</p>
          {state.why && <p className="mt-1" data-ask-ai>{state.why}</p>}
          {!state.correct && (
            <button className="mt-2 text-xs font-bold text-rose-600 hover:underline dark:text-rose-300" onClick={onRetry}>
              Try this one again
            </button>
          )}
        </div>
      )}
    </div>
  );
}

function Quiz({ s, project, onNext }: { s: StageDetail; project: string; onNext: () => void }) {
  const celebrate = useReward();
  const qc = useQueryClient();
  const [answers, setAnswers] = useState<(QuizAnswerState | null)[]>(() => normaliseQuizState(s.quiz_state, s.quiz.length));
  useEffect(() => {
    setAnswers(normaliseQuizState(s.quiz_state, s.quiz.length));
  }, [s.quiz_state, s.quiz.length]);
  const m = useMutation({
    mutationFn: (v: { index: number; answer: number; el: HTMLElement }) => post<QuizResponse>(`/projects/${project}/stages/${s.slug}/quiz`, { index: v.index, answer: v.answer }),
    onSuccess: (r, v) => {
      setAnswers((a) => a.map((x, i) => (i === v.index ? { answer: v.answer, correct: r.correct, right: r.answer, why: r.why } : x)));
      celebrate(r, v.el);
      void qc.invalidateQueries({ queryKey: ["stage", project, s.slug] });
    },
  });
  const answered = answers.filter(Boolean).length;
  const correct = answers.filter((a) => a?.correct).length;
  const all = answered === s.quiz.length;
  return (
    <div className="space-y-4">
      <p className="muted text-sm">Quick check, no pressure: {s.quiz.length > 0 ? "tap an answer and you will see why straight away." : "this stage has no quiz."}</p>
      {s.quiz.map((q, i) => (
        <QuizCard
          key={i}
          i={i}
          q={q}
          state={answers[i] ?? null}
          pending={m.isPending}
          onAnswer={(opt, el) => m.mutate({ index: i, answer: opt, el })}
          onRetry={() => setAnswers((a) => a.map((x, k) => (k === i ? null : x)))}
        />
      ))}
      {m.error && <ErrorState error={m.error} />}
      {(all || s.quiz.length === 0) && (
        <div className="animate-rise flex flex-wrap items-center justify-between gap-3 rounded-3xl bg-gradient-to-r from-blush-100 to-lav-100 p-5 dark:from-plum-800 dark:to-plum-850">
          <p className="font-display text-lg font-bold">{s.quiz.length ? (correct === s.quiz.length ? "All right! Your brain is ready to build." : `${correct} right. The rest will click while you build.`) : "Ready to build."}</p>
          <button className="btn-primary px-6 py-3 text-base" onClick={onNext}>
            Let's build it <ArrowRight size={18} />
          </button>
        </div>
      )}
    </div>
  );
}

function Build({ s, project, onRecall }: { s: StageDetail; project: string; onRecall: () => void }) {
  const passed = s.status.build === "done";
  return (
    <div className="space-y-5">
      {passed && <PassedBar s={s} project={project} onRecall={onRecall} />}
      <article className="card p-5 sm:p-9">
        <Markdown md={s.brief_md} />
      </article>
      <BuildWithAI project={project} stage={s.slug} />
      {s.graded ? (
        <section className="card p-5 sm:p-6">
          <h3 className="mb-3 font-display text-lg font-bold">Check your work</h3>
          <RunPanel project={project} stage={s.slug} lastRun={s.last_run} />
        </section>
      ) : (
        <Checklist project={project} stage={s.slug} items={s.done_when} checked={s.checklist} />
      )}
      <div className="grid gap-5 lg:grid-cols-2 [&>*]:min-w-0">
        <HintLadder project={project} stage={s.slug} revealed={s.hints_revealed ?? {}} />
        <CommandHelpers urlPrefix={s.project?.url_prefix} />
      </div>
    </div>
  );
}

function PassedBar({ s, project, onRecall }: { s: StageDetail; project: string; onRecall: () => void }) {
  return (
    <div className="animate-rise flex flex-wrap items-center gap-4 rounded-3xl bg-gradient-to-r from-mint-100 via-blush-100 to-lav-100 p-5 dark:from-mint-400/15 dark:via-plum-850 dark:to-plum-850">
      <Flower size={52} color="#5fd3a5" />
      <div className="min-w-[13rem] flex-1">
        <p className="font-display text-xl font-bold">Stage passed. You built this!</p>
        <p className="muted text-sm">{s.next ? "Keep the momentum: the next stage is ready." : "That was the last stage. Your whole project has bloomed!"}</p>
      </div>
      <div className="flex flex-wrap gap-2">
        {s.status.recall !== "done" && (
          <button className="btn-soft" onClick={onRecall}>
            <NotebookPen size={16} /> Recall notes +15 XP
          </button>
        )}
        <NextStageButton s={s} project={project} />
      </div>
    </div>
  );
}

function Recall({ s, project }: { s: StageDetail; project: string }) {
  const celebrate = useReward();
  const btn = useRef<HTMLButtonElement>(null);
  const done = s.status.recall === "done";
  const passed = s.status.build === "done";
  const m = useMutation({
    mutationFn: () => post<unknown>(`/projects/${project}/stages/${s.slug}/recall-done`),
    onSuccess: (r) => celebrate(r, btn.current),
  });
  return (
    <div className="space-y-5">
      <article className="card p-5 sm:p-9">
        <p className="muted mb-4 text-sm">Read these as if an interviewer just asked. Tap a question, answer it in your head, then peek.</p>
        <Markdown md={s.recall_md} />
      </article>
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-3xl bg-gradient-to-r from-blush-100 to-lav-100 p-5 dark:from-plum-800 dark:to-plum-850">
        <p className="flex items-center gap-2 font-display text-lg font-bold">
          {done ? (
            <>
              <CheckCircle2 className="text-mint-600" /> Locked in
            </>
          ) : (
            "Revised it?"
          )}
        </p>
        <div className="flex flex-wrap gap-2">
          {!done && (
            <button ref={btn} className={passed ? "btn-soft" : "btn-primary px-6 py-3 text-base"} onClick={() => m.mutate()} disabled={m.isPending}>
              <Check size={18} /> I revised this
            </button>
          )}
          {passed ? (
            <NextStageButton s={s} project={project} />
          ) : (
            <Link to={stagePath(project, s.slug, "build")} className="btn-ghost">
              <ArrowLeft size={16} /> Back to build
            </Link>
          )}
        </div>
      </div>
    </div>
  );
}
