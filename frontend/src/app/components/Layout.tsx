import { Outlet, NavLink } from "react-router";
import { ShieldCheck } from "lucide-react";
import { clsx } from "clsx";
import { AnimatedBackground } from "./AnimatedBackground";

export function Layout() {
  return (
    <div className="min-h-screen font-sans text-slate-900 flex flex-col relative">
      <AnimatedBackground />
      <header className="bg-white/80 backdrop-blur-md border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2 text-slate-900">
            <ShieldCheck className="w-6 h-6 text-blue-600" />
            <span className="font-semibold text-lg tracking-tight">VerifiCore</span>
          </div>
          
          <nav className="flex items-center gap-6">
            <NavItem to="/">Home</NavItem>
            <NavItem to="/scan">Scan Image</NavItem>
            <NavItem to="/report">Analytics</NavItem>
            <NavItem to="/history">History</NavItem>
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-6xl mx-auto w-full px-6 py-10 flex flex-col">
        <Outlet />
      </main>
    </div>
  );
}

function NavItem({ to, children }: { to: string; children: React.ReactNode }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        clsx(
          "text-sm font-medium transition-colors hover:text-blue-600",
          isActive ? "text-blue-600" : "text-slate-500"
        )
      }
    >
      {children}
    </NavLink>
  );
}