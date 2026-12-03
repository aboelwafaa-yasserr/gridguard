"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

export default function DashboardRedirect() {
  const router = useRouter();

  useEffect(() => {
    router.replace("/assets");
  }, [router]);

  return (
    <div className="min-h-[50vh] flex items-center justify-center text-slate-400 text-xs font-mono">
      Loading Substation Explorer...
    </div>
  );
}
