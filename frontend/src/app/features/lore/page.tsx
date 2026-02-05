import Link from "next/link";
import { Button } from "@/components/ui/button";
import { ArrowLeft } from "lucide-react";

export default function LoreFeature() {
  return (
    <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center p-6 relative overflow-hidden">
      <div className="absolute inset-0 z-0">
        <div className="absolute top-[-20%] right-[-10%] w-[50%] h-[50%] bg-emerald-500/10 rounded-full blur-[120px]" />
        <div className="absolute bottom-[-20%] left-[-10%] w-[50%] h-[50%] bg-green-500/10 rounded-full blur-[120px]" />
      </div>

      <div className="relative z-10 max-w-4xl w-full">
        <Link href="/" className="inline-flex items-center text-slate-400 hover:text-white mb-8 transition-colors">
          <ArrowLeft className="w-4 h-4 mr-2" /> Back to Home
        </Link>
        
        <h1 className="text-5xl md:text-7xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-emerald-400 to-green-600 mb-6">
          Lore Engine
        </h1>
        
        <p className="text-xl text-slate-300 mb-12 max-w-2xl leading-relaxed">
          Your story's personal librarian. Using GraphRAG technology, Nolan remembers 
          every detail you've written, allowing you to ask questions in plain English.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-12">
          <div className="p-6 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-sm">
            <h3 className="text-xl font-bold text-white mb-3">Ask Anything</h3>
            <p className="text-slate-400">"When did Sarah first appear?" "What color are the captain's eyes?" Get instant answers from your lore.</p>
          </div>
          <div className="p-6 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-sm">
            <h3 className="text-xl font-bold text-white mb-3">Context Aware</h3>
            <p className="text-slate-400">Understandings the context of your questions to provide accurate answers based on the specific chapter or scene.</p>
          </div>
        </div>

        <Button asChild size="lg" className="bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl px-8 h-12 text-lg">
          <Link href="/engine">
            Query Your Lore
          </Link>
        </Button>
      </div>
    </div>
  );
}
