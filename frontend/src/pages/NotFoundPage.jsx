import { Link } from "react-router-dom";
import { Compass } from "lucide-react";

export default function NotFoundPage() {
  return (
    <div className="grid min-h-screen place-items-center bg-slate-50 px-4">
      <div className="card max-w-md p-10 text-center">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
          <Compass size={26} />
        </div>
        <p className="mt-4 text-5xl font-extrabold tracking-tight text-slate-900">404</p>
        <h1 className="mt-2 text-lg font-bold text-slate-800">Page not found</h1>
        <p className="mt-1 text-sm text-slate-500">
          The page you are looking for does not exist or may have been moved.
        </p>
        <Link to="/dashboard" className="btn-primary mt-6">
          Back to dashboard
        </Link>
      </div>
    </div>
  );
}
