import { useCallback, useEffect } from "react";
import { createBrowserRouter, Link, Navigate, NavLink, Outlet, useLocation, useRouteError } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { Flower2, Home as HomeIcon, Map, Settings as SettingsIcon, Sprout } from "lucide-react";
import { api, isMock, type State } from "./api.ts";
import { applyTheme } from "./theme.ts";
import { RewardProvider } from "./rewards.tsx";
import { AskAI } from "./components/AskAI.tsx";
import { ErrorState, Loading } from "./components/ui.tsx";
import { HeartFlame, Logo } from "./components/Art.tsx";
import { Home } from "./pages/Home.tsx";
import { Welcome } from "./pages/Welcome.tsx";
import { JourneyPage } from "./pages/Journey.tsx";
import { ProjectPage } from "./pages/Project.tsx";
import { StagePage } from "./pages/Stage.tsx";
import { MePage } from "./pages/Me.tsx";
import { PromisePage } from "./pages/Promise.tsx";
import { SettingsPage } from "./pages/Settings.tsx";
import { CelebratePage } from "./pages/Celebrate.tsx";
import { PreviewBanner } from "./components/Preview.tsx";

export const useAppState = () => useQuery({ queryKey: ["state"], queryFn: () => api<State>("/state") });

const NAV = [
  { to: "/", label: "Home", icon: HomeIcon, end: true },
  { to: "/journey", label: "Journey", icon: Map, end: false },
  { to: "/me", label: "Growth", icon: Sprout, end: false },
  { to: "/settings", label: "Settings", icon: SettingsIcon, end: false },
];

function Layout() {
  const state = useAppState();
  const loc = useLocation();
  useEffect(() => {
    if (state.data) applyTheme(state.data.settings.theme);
  }, [state.data?.settings.theme]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [loc.pathname]);
  // Sticky bars below the header (the stage stepper) sit at --header-h.
  const headerRef = useCallback((el: HTMLElement | null) => {
    if (!el) return;
    const set = () => document.documentElement.style.setProperty("--header-h", `${el.offsetHeight}px`);
    set();
    const ro = new ResizeObserver(set);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  if (state.isLoading) return <div className="mx-auto max-w-5xl px-4"><Loading what="Opening Bloom" /></div>;
  if (state.error) return <div className="mx-auto max-w-3xl px-4 py-10"><ErrorState error={state.error} retry={() => void state.refetch()} /></div>;
  const s = state.data!;
  const onWelcome = loc.pathname === "/welcome";
  if (!s.preview && (!s.learner || !s.workspace.ready) && !onWelcome && !loc.pathname.startsWith("/settings")) return <Navigate to="/welcome" replace />;
  if (onWelcome) return <Outlet />;

  const nav = ({ isActive }: { isActive: boolean }) =>
    `inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 font-bold transition ${isActive ? "bg-white text-rose-600 shadow-sm dark:bg-plum-800 dark:text-rose-300" : "text-plum-600 hover:text-rose-600 dark:text-plum-300 dark:hover:text-rose-300"}`;
  return (
    <div className="min-h-screen pb-24 sm:pb-10">
      <header ref={headerRef} className="sticky top-0 z-30 border-b border-blush-200/70 bg-blush-50/80 backdrop-blur-md dark:border-plum-800 dark:bg-plum-950/80">
        <div className="mx-auto flex max-w-5xl items-center gap-3 px-4 py-2.5 text-sm">
          <Link to="/" className="flex items-center gap-2 font-display text-lg font-bold tracking-tight">
            <Logo size={26} /> Bloom
          </Link>
          <nav className="ml-4 hidden gap-1 rounded-full bg-blush-100/70 p-1 sm:flex dark:bg-plum-900">
            {NAV.map((n) => (
              <NavLink key={n.to} to={n.to} end={n.end} className={nav}>
                <n.icon size={15} /> {n.label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2">
            {isMock() && <span className="chip bg-lav-100 text-lav-500 dark:bg-plum-800">mock data</span>}
            {s.preview && (
              <Link to="/settings#preview" className="chip bg-peach-100 text-plum-700 dark:bg-plum-800 dark:text-peach-200" title="Preview mode: your real progress is safe and hidden">
                Preview
              </Link>
            )}
            <Link to="/me" className="chip gap-1 bg-white py-1 text-plum-700 shadow-sm dark:bg-plum-900 dark:text-plum-200" title={`${s.streak.current}-day streak`}>
              <HeartFlame size={18} lit={s.streak.today_done} /> {s.streak.current}
            </Link>
            <Link to="/me" className="chip bg-gradient-to-r from-rose-500 to-lav-400 py-1 text-white shadow-sm" title="Total XP">
              <Flower2 size={14} /> {s.xp.toLocaleString()} XP
            </Link>
          </div>
        </div>
      </header>
      {s.preview && <PreviewBanner />}
      <main className="mx-auto max-w-5xl px-4 py-6">
        <Outlet />
      </main>
      <nav className="fixed inset-x-3 bottom-3 z-30 flex justify-around rounded-full border border-blush-200 bg-white/90 p-1.5 shadow-lg backdrop-blur sm:hidden dark:border-plum-800 dark:bg-plum-900/90" aria-label="Main">
        {NAV.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => `flex flex-1 flex-col items-center rounded-full py-1 text-[11px] font-bold ${isActive ? "bg-blush-100 text-rose-600 dark:bg-plum-800 dark:text-rose-300" : "text-plum-500"}`}>
            <n.icon size={18} />
            {n.label}
          </NavLink>
        ))}
      </nav>
      <AskAI />
    </div>
  );
}

function Root() {
  return (
    <RewardProvider>
      <Layout />
    </RewardProvider>
  );
}

function RouteError() {
  const error = useRouteError();
  return (
    <div className="mx-auto max-w-3xl p-6">
      <ErrorState error={error} />
      <Link to="/" className="btn-soft">
        Back home
      </Link>
    </div>
  );
}

function NotFound() {
  return (
    <div className="py-16 text-center">
      <h1 className="text-2xl font-bold">Nothing blooms here</h1>
      <p className="muted mt-2">
        This page does not exist. <Link to="/" className="font-bold text-rose-600 underline">Go home</Link>.
      </p>
    </div>
  );
}

export const router = createBrowserRouter([
  {
    element: <Root />,
    errorElement: <RouteError />,
    children: [
      { path: "/", element: <Home /> },
      { path: "/welcome", element: <Welcome /> },
      { path: "/journey", element: <JourneyPage /> },
      { path: "/projects/:slug", element: <ProjectPage /> },
      { path: "/projects/:slug/stages/:stage", element: <StagePage /> },
      { path: "/me", element: <MePage /> },
      { path: "/promise", element: <PromisePage /> },
      { path: "/settings", element: <SettingsPage /> },
      { path: "/celebrate/:tier", element: <CelebratePage /> },
      { path: "*", element: <NotFound /> },
    ],
  },
]);
