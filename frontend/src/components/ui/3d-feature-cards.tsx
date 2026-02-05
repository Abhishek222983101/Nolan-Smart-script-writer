import React, { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import Link from 'next/link';

const FeatureShowcase = () => {
  const [activeIndex, setActiveIndex] = useState(0);
  const [mousePosition, setMousePosition] = useState({ x: 0, y: 0 });
  const containerRef = useRef<HTMLDivElement>(null);

  const features = [
    {
      id: 1,
      title: "Logic Visualization",
      description: "See your story's structure in real-time. Our 3D knowledge graph tracks every character, object, and connection as you type.",
      icon: "🕸️",
      color: "from-cyan-500 to-blue-600",
      shadowColor: "shadow-cyan-500/20",
      link: "/features/graph"
    },
    {
      id: 2,
      title: "Continuity Guard",
      description: "Never contradict yourself again. The engine flags impossible timelines, resurrected characters, and trait changes instantly.",
      icon: "🛡️",
      color: "from-rose-500 to-red-600",
      shadowColor: "shadow-rose-500/20",
      link: "/features/continuity"
    },
    {
      id: 3,
      title: "Emotional Pulse",
      description: "Fine-tuned DistilBERT models analyze narrative tension, visualizing your story's heartbeat in a real-time arc.",
      icon: "💓",
      color: "from-purple-500 to-indigo-600",
      shadowColor: "shadow-purple-500/20",
      link: "/features/tension"
    },
    {
      id: 4,
      title: "Lore Engine",
      description: "Ask your story questions. Our GraphRAG system remembers every detail, from eye colors to planet locations.",
      icon: "🧠",
      color: "from-emerald-500 to-green-600",
      shadowColor: "shadow-emerald-500/20",
      link: "/features/lore"
    },
  ];

  useEffect(() => {
    const interval = setInterval(() => {
      setActiveIndex((prevIndex) => (prevIndex + 1) % features.length);
    }, 5000);
    
    return () => clearInterval(interval);
  }, [features.length]);
  
  useEffect(() => {
    if (!containerRef.current) return;
    
    const handleMouseMove = (e: MouseEvent) => {
      if (!containerRef.current) return;
      const rect = containerRef.current.getBoundingClientRect();
      setMousePosition({
        x: e.clientX - rect.left,
        y: e.clientY - rect.top
      });
    };
    
    const container = containerRef.current;
    container.addEventListener('mousemove', handleMouseMove);
    
    return () => {
      container?.removeEventListener('mousemove', handleMouseMove);
    };
  }, []);

  const calculateRotation = (index: number) => {
    if (!containerRef.current || index !== activeIndex) return { x: 0, y: 0 };
    
    const rect = containerRef.current.getBoundingClientRect();
    const centerX = rect.width / 2;
    const centerY = rect.height / 2;
    
    // Calculate rotation based on mouse position relative to center
    const rotateY = ((mousePosition.x - centerX) / centerX) * 10;
    const rotateX = ((centerY - mousePosition.y) / centerY) * 10;
    
    return { x: rotateX, y: rotateY };
  };

  return (
    <div 
      id="features"
      className="w-full min-h-screen bg-slate-950 flex flex-col items-center justify-center py-20 px-6 overflow-hidden"
      ref={containerRef}
    >
      <div className="max-w-7xl mx-auto text-center mb-16 relative">
        <div className="absolute inset-0 -z-10">
          <div className="absolute inset-0 bg-gradient-radial from-indigo-500/10 to-transparent rounded-full blur-3xl opacity-30 animate-pulse"></div>
        </div>
        <h2 className="text-4xl md:text-5xl lg:text-6xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400 tracking-tight mb-6">
          The 4 Engines of Nolan
        </h2>
        <p className="text-slate-400 text-xl max-w-3xl mx-auto leading-relaxed">
          A neuro-symbolic pipeline designed to enhance, not replace, human creativity.
        </p>
      </div>
      
      <div className="relative w-full max-w-6xl mx-auto">
        {/* Background elements */}
        <div className="absolute inset-0 -z-10">
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] bg-gradient-radial from-slate-800/30 to-transparent rounded-full blur-3xl"></div>
          <div className="absolute top-20 left-20 w-40 h-40 bg-cyan-500/10 rounded-full blur-3xl animate-float"></div>
          <div className="absolute bottom-20 right-20 w-60 h-60 bg-purple-500/10 rounded-full blur-3xl animate-float-delay"></div>
        </div>
        
        {/* Feature cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
          {features.map((feature, index) => (
            <motion.div
              key={feature.id}
              className={`relative rounded-2xl overflow-hidden backdrop-blur-sm bg-white/5 border border-white/10 p-8 
                ${index === activeIndex ? feature.shadowColor : 'shadow-xl'} 
                transition-all duration-300 h-full cursor-pointer`}
              initial={{ opacity: 0, y: 20 }}
              animate={{ 
                opacity: 1, 
                y: 0,
                rotateX: calculateRotation(index).x,
                rotateY: calculateRotation(index).y,
                scale: index === activeIndex ? 1.05 : 0.98,
                zIndex: index === activeIndex ? 20 : 10
              }}
              transition={{
                type: "spring",
                stiffness: 300,
                damping: 20,
                duration: 0.4
              }}
              onClick={() => setActiveIndex(index)}
              whileHover={{ scale: 1.03 }}
            >
              <div className="absolute inset-0 -z-10">
                <div className={`absolute inset-0 opacity-${index === activeIndex ? '50' : '30'} 
                  bg-gradient-to-br ${feature.color} blur-[2px]`}
                />
              </div>

              <div className="relative z-10 flex flex-col h-full">
                <div className={`text-5xl mb-6 p-4 rounded-2xl bg-gradient-to-br ${feature.color} bg-opacity-20 inline-block w-fit`}>
                  {feature.icon}
                </div>
                
                <h3 className="text-2xl font-bold text-white mb-4">{feature.title}</h3>
                
                <p className="text-slate-300 leading-relaxed mb-6 flex-grow">{feature.description}</p>
                
                <div className="flex items-center mt-auto">
                  <Link href={feature.link} className="w-full">
                    <motion.button
                      whileHover={{ scale: 1.05 }}
                      whileTap={{ scale: 0.98 }}
                      className={`px-5 py-2 rounded-lg text-white bg-gradient-to-r ${feature.color}
                        hover:shadow-lg transition-all duration-300 font-medium text-sm w-full`}
                    >
                      Learn More
                    </motion.button>
                  </Link>
                </div>
              </div>
              
              {/* Interactive highlight effect */}
              {index === activeIndex && (
                <motion.div 
                  className="absolute inset-0 bg-gradient-to-r from-white/5 to-transparent pointer-events-none"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: [0, 0.1, 0] }}
                  transition={{ duration: 1.5, repeat: Infinity }}
                />
              )}
              
              {/* Bottom highlight line */}
              <motion.div 
                className={`absolute bottom-0 left-0 h-1 bg-gradient-to-r ${feature.color}`}
                initial={{ width: "0%" }}
                animate={{ width: index === activeIndex ? "100%" : "0%" }}
                transition={{ duration: 0.7, ease: "easeInOut" }}
              />
            </motion.div>
          ))}
        </div>
      </div>

      {/* Navigation dots */}
      <div className="flex items-center justify-center mt-16 space-x-3">
        {features.map((_, index) => (
          <button 
            key={index}
            onClick={() => setActiveIndex(index)}
            className={`w-3 h-3 rounded-full transition-all duration-300
              ${index === activeIndex 
                ? 'bg-white w-10' 
                : 'bg-white/30 hover:bg-white/50'}`}
            aria-label={`Go to slide ${index + 1}`}
          />
        ))}
      </div>
    </div>
  );
};

export default FeatureShowcase;
