"use client";

import HeroSection_05 from "@/components/ui/hero-section-with-gradient";
import FeatureShowcase from "@/components/ui/3d-feature-cards";

export default function Home() {
  return (
    <div className="bg-slate-950 min-h-screen">
      <HeroSection_05 />
      <FeatureShowcase />
      
      {/* Footer */}
      <footer className="bg-slate-950 border-t border-slate-900 py-12 px-6">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row justify-between items-center gap-6">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-cyan-500 to-indigo-600 flex items-center justify-center">
              <span className="text-white font-bold text-sm">N</span>
            </div>
            <span className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-white/70">
              NOLAN
            </span>
          </div>
          
          <div className="text-slate-500 text-sm">
            © 2026 NOLAN Scriptwriter. Built for TSEC Hacks.
          </div>
          
          <div className="flex gap-6 text-sm text-slate-400">
            <a href="#" className="hover:text-white transition-colors">Privacy</a>
            <a href="#" className="hover:text-white transition-colors">Terms</a>
            <a href="#" className="hover:text-white transition-colors">GitHub</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
