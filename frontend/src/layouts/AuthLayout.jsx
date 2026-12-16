import { Outlet } from "react-router-dom";
import { Activity, LifeBuoy, ShieldCheck, Ticket } from "lucide-react";

const highlights = [
  { icon: Ticket, title: "One place for every request", text: "Raise, track, and resolve IT support tickets with full visibility." },
  { icon: Activity, title: "Real-time status tracking", text: "Follow each ticket from open to resolved with a transparent audit trail." },
  { icon: ShieldCheck, title: "Role-aware security", text: "Employees, agents, and administrators each get exactly the access they need." },
];

export default function AuthLayout() {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="relative hidden overflow-hidden bg-brand-950 px-10 py-12 text-white lg:flex lg:flex-col lg:justify-between">
        <div className="absolute -right-24 -top-24 h-96 w-96 rounded-full bg-brand-600/30 blur-3xl" />
        <div className="absolute -bottom-32 -left-20 h-96 w-96 rounded-full bg-indigo-500/20 blur-3xl" />

        <div className="relative flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-white/10 ring-1 ring-white/20">
            <LifeBuoy size={24} />
          </div>
          <div>
            <p className="text-lg font-extrabold tracking-tight">HelpDesk Pro</p>
            <p className="text-xs uppercase tracking-[0.2em] text-brand-200">IT Service Desk</p>
          </div>
        </div>

        <div className="relative max-w-lg">
          <p className="mb-3 inline-flex rounded-full border border-white/15 bg-white/5 px-3 py-1 text-xs font-semibold text-brand-100">
            Built for modern IT teams
          </p>
          <h1 className="text-4xl font-extrabold leading-tight tracking-tight">
            Support requests, resolved faster.
          </h1>
          <p className="mt-4 max-w-md text-sm leading-relaxed text-brand-100/80">
            A professional service desk platform for employees and IT teams — with ticket
            workflows, assignment, collaboration, and live analytics.
          </p>

          <div className="mt-10 space-y-5">
            {highlights.map(({ icon: Icon, title, text }) => (
              <div key={title} className="flex items-start gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white/10 text-brand-100 ring-1 ring-white/10">
                  <Icon size={17} />
                </div>
                <div>
                  <p className="text-sm font-bold text-white">{title}</p>
                  <p className="mt-0.5 text-xs leading-relaxed text-brand-100/70">{text}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        <p className="relative text-xs text-brand-200/60">
          © {new Date().getFullYear()} HelpDesk Pro. All rights reserved.
        </p>
      </div>

      <div className="flex items-center justify-center bg-slate-50 px-4 py-12 sm:px-8">
        <div className="w-full max-w-md">
          <div className="mb-8 flex items-center gap-2.5 lg:hidden">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 text-white">
              <LifeBuoy size={22} />
            </div>
            <div>
              <p className="text-md font-extrabold tracking-tight text-slate-900">HelpDesk Pro</p>
              <p className="text-[10px] uppercase tracking-widest text-slate-400">IT Service Desk</p>
            </div>
          </div>
          <Outlet />
        </div>
      </div>
    </div>
  );
}
