import Link from "next/link";
import { Button } from "@/components/ui/button";
import { ArrowLeft } from "lucide-react";

export default function ContinuityFeature() {
  return (
    <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center p-6 relative overflow-hidden">
      <div className="absolute inset-0 z-0">
        <div className="absolute top-[-20%] right-[-10%] w-[50%] h-[50%] bg-rose-500/10 rounded-full blur-[120px]" />
        <div className="absolute bottom-[-20%] left-[-10%] w-[50%] h-[50%] bg-orange-500/10 rounded-full blur-[120px]" />
      </div>

      <div className="relative z-10 max-w-4xl w-full">
        <Link href="/" className="inline-flex items-center text-slate-400 hover:text-white mb-8 transition-colors">
          <ArrowLeft className="w-4 h-4 mr-2" /> Back to Home
        </Link>
        
        <h1 className="text-5xl md:text-7xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-rose-400 to-red-600 mb-6">
          Continuity Guard
        </h1>
        
        <p className="text-xl text-slate-300 mb-12 max-w-2xl leading-relaxed">
          The Neuro-Symbolic engine never forgets. If you kill a character in Chapter 3 
          and try to use them in Chapter 5, Nolan will flag it instantly.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-12">
          <div className="p-6 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-sm">
            <h3 className="text-xl font-bold text-white mb-3">Logic Checks</h3>
            <p className="text-slate-400">Detects resurrections, impossible travel times, and conflicting character traits (e.g., eye color changes).</p>
          </div>
          <div className="p-6 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-sm">
            <h3 className="text-xl font-bold text-white mb-3">Instant Alerts</h3>
            <p className="text-slate-400">Non-intrusive toast notifications appear the moment a contradiction is detected, keeping you in the flow.</p>
          </div>
        </div>

        <Button asChild size="lg" className="bg-rose-600 hover:bg-rose-500 text-white rounded-xl px-8 h-12 text-lg">
          <Link href="/engine">
            Test Continuity
          </Link>
        </Button>
      </div>
    </div>
  );
}
