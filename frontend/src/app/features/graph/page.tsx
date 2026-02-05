import Link from "next/link";
import { Button } from "@/components/ui/button";
import { ArrowLeft } from "lucide-react";

export default function GraphFeature() {
  return (
    <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center p-6 relative overflow-hidden">
      <div className="absolute inset-0 z-0">
        <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] bg-cyan-500/10 rounded-full blur-[120px]" />
        <div className="absolute bottom-[-20%] right-[-10%] w-[50%] h-[50%] bg-indigo-500/10 rounded-full blur-[120px]" />
      </div>

      <div className="relative z-10 max-w-4xl w-full">
        <Link href="/" className="inline-flex items-center text-slate-400 hover:text-white mb-8 transition-colors">
          <ArrowLeft className="w-4 h-4 mr-2" /> Back to Home
        </Link>
        
        <h1 className="text-5xl md:text-7xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-cyan-400 to-blue-600 mb-6">
          Logic Visualization
        </h1>
        
        <p className="text-xl text-slate-300 mb-12 max-w-2xl leading-relaxed">
          Nolan's Knowledge Graph visualizes your story's structure in real-time. 
          Every character, location, and object is a node; every relationship is a link.
          See the shape of your narrative as you write it.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-12">
          <div className="p-6 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-sm">
            <h3 className="text-xl font-bold text-white mb-3">Real-time Updates</h3>
            <p className="text-slate-400">The graph evolves instantly as you type. New character introduced? A node appears. New location mentioned? It's linked.</p>
          </div>
          <div className="p-6 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-sm">
            <h3 className="text-xl font-bold text-white mb-3">3D Navigation</h3>
            <p className="text-slate-400">Explore your universe in full 3D. Zoom, rotate, and click on nodes to see detailed lore and metadata.</p>
          </div>
        </div>

        <Button asChild size="lg" className="bg-cyan-600 hover:bg-cyan-500 text-white rounded-xl px-8 h-12 text-lg">
          <Link href="/engine">
            Experience the Graph
          </Link>
        </Button>
      </div>
    </div>
  );
}
