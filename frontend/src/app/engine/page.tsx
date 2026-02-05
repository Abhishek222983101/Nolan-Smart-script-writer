"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import dynamic from "next/dynamic";
import Editor from "@monaco-editor/react";
import SpriteText from "three-spritetext";
import { TextureButton } from "@/components/ui/texture-button";
import { TypingAnimation } from "@/components/ui/typing-animation";
import { ChevronRight, ArrowRight } from "lucide-react";
import Link from "next/link";

// Dynamic import for 3D graph (needs client-side only)
const ForceGraph3D = dynamic(() => import("react-force-graph-3d"), {
  ssr: false,
  loading: () => (
    <div className="flex items-center justify-center h-full bg-slate-950">
      <div className="text-indigo-400 animate-pulse">Loading Knowledge Graph...</div>
    </div>
  ),
});

// Types
interface GraphNode {
  id: string;
  name: string;
  type: string;
  color: string;
  size: number;
  data: Record<string, unknown>;
}

interface GraphLink {
  source: string;
  target: string;
  type: string;
  label: string;
  color: string;
}

interface GraphData {
  nodes: GraphNode[];
  links: GraphLink[];
}

interface Contradiction {
  type: string;
  severity: string;
  entity: string;
  attribute: string;
  original_value: string;
  new_value: string;
  message: string;
  suggestion: string;
}

interface Chapter {
  number: number;
  title: string;
  content: string;
}

// API base URL
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Default tension data (used as fallback)
const DEFAULT_tensionData = [10, 25, 35, 55, 85];

export default function EnginePage() {
  // State
  const [editorContent, setEditorContent] = useState<string>("");
  const [graphData, setGraphData] = useState<GraphData>({ nodes: [], links: [] });
  const [contradictions, setContradictions] = useState<Contradiction[]>([]);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [chapters, setChapters] = useState<Chapter[]>([]);
  const [currentChapter, setCurrentChapter] = useState<number>(1);
  const [isDemoLoaded, setIsDemoLoaded] = useState(false);
  const [apiStatus, setApiStatus] = useState<string>("checking...");
  
  // Tension state
  const [tensionData, setTensionData] = useState<number[]>(DEFAULT_tensionData);
  const [tensionModel, setTensionModel] = useState<string>("loading...");
  
  // AI Assistant state
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [isLoadingSuggestions, setIsLoadingSuggestions] = useState(false);
  const [showAssistant, setShowAssistant] = useState(false);
  const [showRightDrawer, setShowRightDrawer] = useState(false);
  
  // RAG Query state
  const [queryInput, setQueryInput] = useState("");
  const [queryResult, setQueryResult] = useState<{answer: string; sources: any[]} | null>(null);
  const [isQuerying, setIsQuerying] = useState(false);
  
  // Reset state
  const [isResetting, setIsResetting] = useState(false);

  // Track if we're switching chapters (to skip auto-analysis)
  const [isSwitchingChapter, setIsSwitchingChapter] = useState(false);

  // Refs for graph
  const graphContainerRef = useRef<HTMLDivElement>(null);
  const graphRef = useRef<any>(null);
  const [graphDimensions, setGraphDimensions] = useState({ width: 600, height: 400 });

  const [graphRefreshKey, setGraphRefreshKey] = useState(0);

  // Check API status on mount
  useEffect(() => {
    fetch(`${API_URL}/`)
      .then((res) => res.json())
      .then((data) => setApiStatus(data.status || "connected"))
      .catch(() => setApiStatus("offline - using mock data"));
  }, []);

  // Fetch tension data when demo is loaded
  const fetchTensionData = async () => {
    try {
      const response = await fetch(`${API_URL}/tension-chapters`, { method: "POST" });
      if (response.ok) {
        const data = await response.json();
        if (data.tensions && data.tensions.length > 0) {
          // Convert to percentages (0-100)
          const scores = data.tensions.map((t: { tension: number }) => Math.round(t.tension * 100));
          setTensionData(scores);
          setTensionModel(data.model || "DistilBERT");
          console.log("Tension data loaded:", scores, "Model:", data.model);
        }
      }
    } catch (error) {
      console.log("Using default tension data");
      setTensionModel("mock");
    }
  };

  // Update graph dimensions when container resizes
  useEffect(() => {
    const updateDimensions = () => {
      if (graphContainerRef.current) {
        const { width, height } = graphContainerRef.current.getBoundingClientRect();
        setGraphDimensions({ width: width || 600, height: height || 400 });
      }
    };

    updateDimensions();
    window.addEventListener("resize", updateDimensions);
    return () => window.removeEventListener("resize", updateDimensions);
  }, []);

  // Zoom to fit and configure forces when graph data changes
  useEffect(() => {
    if (graphRef.current && graphData.nodes.length > 0) {
      // Configure forces for spread-out star map look
      const fg = graphRef.current;
      
      // Stronger repulsion = more spread out (less hairball)
      fg.d3Force?.("charge")?.strength(-500);
      
      // Longer links = more space between connected nodes
      fg.d3Force?.("link")?.distance(150);
      
      // Add center force to keep graph centered
      fg.d3Force?.("center")?.strength(0.05);
      
      // Zoom to fit after simulation settles
      setTimeout(() => {
        fg.zoomToFit?.(400, 100);
      }, 1500);
    }
  }, [graphData]);

  // Export graph as image
  const exportGraph = () => {
    if (graphRef.current) {
      // For 3D graph, we need to handle export differently or rely on canvas capture
      // Ideally react-force-graph-3d has a method, or we use the canvas ref
      // Setting preserveDrawingBuffer: true in the component is key for this working
      
      // Attempt to access the canvas from the container
      const canvas = graphContainerRef.current?.querySelector("canvas");
      if (canvas) {
        const link = document.createElement("a");
        link.download = "nolan-knowledge-graph.png";
        link.href = canvas.toDataURL("image/png");
        link.click();
      }
    }
  };

  // Load demo story
  const loadDemo = async () => {
    setIsLoading(true);
    try {
      // Step 1: Load demo and get graph
      console.log("Loading demo from:", `${API_URL}/load-demo`);
      const response = await fetch(`${API_URL}/load-demo`, { method: "POST" });
      const data = await response.json();
      console.log("Load demo response:", data);

      // Handle graph data - check both possible structures
      const graphDataResponse = data.graph_data || data.graphData || { nodes: [], links: [] };
      setGraphData(graphDataResponse);
      setIsDemoLoaded(true);

      // Step 2: Fetch tension data from the real model
      fetchTensionData();

      // Step 3: Load chapters (try both endpoints)
      console.log("Loading chapters...");
      let chaptersData = null;
      
      // Try /chapters first (our API)
      try {
        const chaptersResponse = await fetch(`${API_URL}/chapters`);
        if (chaptersResponse.ok) {
          chaptersData = await chaptersResponse.json();
          console.log("Chapters response:", chaptersData);
        }
      } catch (e) {
        console.log("Chapters endpoint failed, trying demo-chapters");
      }

      // Extract chapters array safely
      const chaptersArray = chaptersData?.chapters || chaptersData || [];
      
      if (Array.isArray(chaptersArray) && chaptersArray.length > 0) {
        setChapters(chaptersArray);
        setEditorContent(chaptersArray[0].content || "");
      } else {
        console.log("No chapters found, using mock");
        loadMockData();
      }
    } catch (error) {
      console.error("Failed to load demo:", error);
      // Use mock data if API not available
      loadMockData();
    }
    setIsLoading(false);
  };

  // Mock data for offline development
  const loadMockData = () => {
    console.log("Loading mock data...");
    const mockGraph: GraphData = {
      nodes: [
        { id: "Elena Vasquez", name: "Elena Vasquez", type: "character", color: "#6366f1", size: 15, data: { eye_color: "green", age: 42 } },
        { id: "Marcus Chen", name: "Marcus Chen", type: "character", color: "#6366f1", size: 15, data: { eye_color: "brown" } },
        { id: "James Okonkwo", name: "James Okonkwo", type: "character", color: "#6366f1", size: 15, data: {} },
        { id: "Sarah Webb", name: "Sarah Webb", type: "character", color: "#6366f1", size: 15, data: { hair_color: "red", eye_color: "blue" } },
        { id: "Maria Vasquez", name: "Maria Vasquez", type: "character", color: "#6366f1", size: 10, data: { age: 12 } },
        { id: "Horizon", name: "Horizon", type: "location", color: "#22d3ee", size: 12, data: { type: "starship" } },
        { id: "Archive Station", name: "Archive Station", type: "location", color: "#22d3ee", size: 12, data: { type: "alien structure" } },
        { id: "Kepler-442b", name: "Kepler-442b", type: "location", color: "#22d3ee", size: 12, data: { type: "planet" } },
        { id: "Earth", name: "Earth", type: "location", color: "#22d3ee", size: 12, data: { type: "planet" } },
      ],
      links: [
        { source: "Elena Vasquez", target: "Marcus Chen", type: "colleague", label: "colleague", color: "#9C27B0" },
        { source: "Elena Vasquez", target: "James Okonkwo", type: "colleague", label: "colleague", color: "#9C27B0" },
        { source: "Elena Vasquez", target: "Maria Vasquez", type: "mother", label: "mother of", color: "#E91E63" },
        { source: "Marcus Chen", target: "Sarah Webb", type: "colleague", label: "colleague", color: "#9C27B0" },
        { source: "Elena Vasquez", target: "Horizon", type: "commands", label: "commands", color: "#FF9800" },
        { source: "Horizon", target: "Kepler-442b", type: "traveling_to", label: "traveling to", color: "#9E9E9E" },
        { source: "Kepler-442b", target: "Archive Station", type: "orbits", label: "has in orbit", color: "#9E9E9E" },
        { source: "Maria Vasquez", target: "Earth", type: "located_at", label: "lives on", color: "#9E9E9E" },
      ],
    };
    setGraphData(mockGraph);
    setIsDemoLoaded(true);

    // Mock chapters
    const mockChapters: Chapter[] = [
      { 
        number: 1, 
        title: "The Discovery", 
        content: `Captain Elena Vasquez stood on the bridge of the starship Horizon, her piercing green eyes fixed on the viewport. At forty-two, she had commanded vessels for fifteen years, but nothing had prepared her for this.

"Captain, the signal is definitely artificial," said Dr. Marcus Chen, the ship's chief scientist. The young physicist adjusted his wire-rimmed glasses, his dark hair disheveled from another sleepless night in the lab.

Elena turned to face him. "Origin?"

"Kepler-442b. The signal has been repeating for approximately two thousand years." Marcus pulled up a holographic display. "It's a mathematical sequence. Prime numbers."

First Officer James Okonkwo, a tall Nigerian man with a commanding presence, stepped forward. "Could be a trap. The Syndicate has been known to use false signals."

"The Syndicate doesn't have technology that can broadcast for two millennia," Elena replied. She made her decision. "Set course for Kepler-442b. Maximum velocity."

The Horizon hummed as its quantum drives engaged, carrying its crew of forty-seven souls toward the unknown.` 
      },
      { 
        number: 5, 
        title: "Inside the Archive", 
        content: `ERROR_CHAPTER: This chapter contains intentional continuity errors for demo purposes.

The shuttle docked with surprising ease, as if the station had been designed for vessels like theirs. Elena led the team through corridors of flowing alien architecture, her blue eyes scanning for threats.

Marcus recorded everything with his scanner. "The technology here is beyond anything we've imagined. Quantum computing, artificial gravity, materials we can't even identify."

Sarah touched a wall, and it responded with light. "It's interactive. The station is trying to communicate."

Note: This chapter deliberately changes Elena's eye color from green to blue to test the continuity detection system.` 
      },
    ];
    setChapters(mockChapters);
    setEditorContent(mockChapters[0].content);
  };

  // Analyze text for entities and contradictions
  const analyzeText = async () => {
    if (!editorContent.trim()) return;

    setIsAnalyzing(true);
    try {
      const response = await fetch(`${API_URL}/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: editorContent,
          chapter_number: currentChapter,
          store_in_memory: true,
        }),
      });

      if (response.ok) {
        const data = await response.json();
        const newGraphData = data.graph_data || data.graphData || graphData;
        setGraphData(newGraphData);
        setContradictions(data.contradictions || []);
        // Force graph refresh
        setGraphRefreshKey(prev => prev + 1);
      } else {
        throw new Error("API returned error");
      }
    } catch (error) {
      console.error("Analysis failed:", error);
      // Mock contradiction for demo - detect "blue eyes" when Elena has green
      if (editorContent.toLowerCase().includes("blue eyes") && isDemoLoaded) {
        setContradictions([
          {
            type: "PHYSICAL_CHANGE",
            severity: "critical",
            entity: "Elena Vasquez",
            attribute: "eye_color",
            original_value: "green",
            new_value: "blue",
            message: "Elena Vasquez's eye_color changed from 'green' to 'blue'",
            suggestion: "Consider using 'green' instead, or update Chapter 1",
          },
        ]);
      } else {
        setContradictions([]);
      }
    }
    setIsAnalyzing(false);
  };

  // Debounced analysis - runs automatically when typing stops
  useEffect(() => {
    // Skip initial empty state or during chapter switching
    if (!editorContent || isSwitchingChapter) return;
    
    const timer = setTimeout(() => {
      console.log("Auto-analyzing text...");
      analyzeText();
    }, 1500); // 1.5s debounce
    
    return () => clearTimeout(timer);
  }, [editorContent, isSwitchingChapter]);

  // Handle node click
  const handleNodeClick = useCallback((node: any) => {
    setSelectedNode(node as GraphNode);
    setShowRightDrawer(true);
  }, []);

  // Switch chapter - clears alerts to prevent "ghost" errors
  const switchChapter = (chapterNum: number) => {
    const chapter = chapters.find((c) => c.number === chapterNum);
    if (chapter) {
      // Set flag to prevent auto-analysis during switch
      setIsSwitchingChapter(true);
      
      // Clear all transient state first
      setContradictions([]);
      setSelectedNode(null);
      setQueryResult(null);
      
      // Then update chapter
      setCurrentChapter(chapterNum);
      setEditorContent(chapter.content);
      
      // Reset flag after a delay (longer than debounce)
      setTimeout(() => setIsSwitchingChapter(false), 2000);
    }
  };

  // AI Assistant - Get plot suggestions
  const getSuggestions = async () => {
    setIsLoadingSuggestions(true);
    setShowAssistant(true);
    setShowRightDrawer(true); // Suggestions show in right drawer too
    try {
      const response = await fetch(`${API_URL}/suggest`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          recent_text: editorContent.slice(-500),
          num_suggestions: 3,
        }),
      });
      
      if (response.ok) {
        const data = await response.json();
        setSuggestions(data.suggestions || []);
      } else {
        throw new Error("API error");
      }
    } catch (error) {
      console.error("Suggestions failed:", error);
      // Mock suggestions
      setSuggestions([
        "Elena discovers a hidden message in the alien symbols that changes everything.",
        "Marcus realizes the signal wasn't meant as a warning - it was a trap.",
        "The crew must choose between returning to Earth with their knowledge or going deeper into the station.",
      ]);
    }
    setIsLoadingSuggestions(false);
  };

  // RAG Query - Ask about the story
  const queryStory = async () => {
    if (!queryInput.trim()) return;
    
    setIsQuerying(true);
    setQueryResult(null); // Clear previous result
    
    try {
      console.log("Sending query:", queryInput);
      const response = await fetch(`${API_URL}/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: queryInput }),
      });
      
      const data = await response.json();
      console.log("Query result:", data);

      if (response.ok) {
        let answerText = "";
        
        if (data.answer && data.answer.length > 0 && !data.answer.includes("Based on the story context")) {
           // Good answer
           answerText = data.answer;
        } else if (data.sources && data.sources.length > 0) {
           // Fallback to source text if answer is generic
           const sourceText = data.sources[0].text || "context";
           answerText = `Found in ${data.sources[0].source}: "${sourceText.substring(0, 150)}..."`;
        } else {
           answerText = "The engine couldn't find relevant lore for that query in the current graph.";
        }

        setQueryResult({ answer: answerText, sources: data.sources || [] });
      } else {
        console.error("Query API error status:", response.status);
        throw new Error("API error");
      }
    } catch (error) {
      console.error("Query failed:", error);
      setQueryResult({
        answer: "I'm having trouble connecting to the Knowledge Base. Please ensure the backend is running.",
        sources: []
      });
    }
    setIsQuerying(false);
  };

  // Reset Universe - Clear graph for clean demo transitions
  const resetUniverse = async () => {
    setIsResetting(true);
    try {
      await fetch(`${API_URL}/reset_graph`, { method: "DELETE" });
      // Clear all local state
      setGraphData({ nodes: [], links: [] });
      setContradictions([]);
      setEditorContent("");
      setChapters([]);
      setIsDemoLoaded(false);
      setSelectedNode(null);
      setQueryResult(null);
      setSuggestions([]);
      setGraphRefreshKey(prev => prev + 1);
      console.log("Universe destroyed - ready for fresh start");
    } catch (error) {
      console.error("Reset failed:", error);
      // Still clear local state even if API fails
      setGraphData({ nodes: [], links: [] });
      setIsDemoLoaded(false);
    }
    setIsResetting(false);
  };

  // Get severity color
  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case "critical":
        return "bg-red-500/10 border-red-500 text-red-400";
      case "warning":
        return "bg-yellow-500/10 border-yellow-500 text-yellow-400";
      default:
        return "bg-blue-500/10 border-blue-500 text-blue-400";
    }
  };

  // Deduplicate contradictions by message
  const uniqueContradictions = contradictions.filter(
    (c, index, self) => index === self.findIndex((t) => t.message === c.message)
  );

  // Generate SVG path for tension arc
  const generateTensionPath = () => {
    const width = 360;
    const height = 60;
    const padding = 10;
    const points = tensionData.map((value, index) => {
      const x = padding + (index / (tensionData.length - 1)) * (width - 2 * padding);
      const y = height - padding - (value / 100) * (height - 2 * padding);
      return `${x},${y}`;
    });
    return points.join(" ");
  };

  return (
    <div className="h-screen w-screen bg-slate-950 text-white flex flex-col overflow-hidden relative">
      
      {/* Background Graph Layer */}
      <div className="absolute inset-0 z-0">
        <div ref={graphContainerRef} className="w-full h-full bg-slate-950">
          {graphData.nodes.length > 0 ? (
            <ForceGraph3D
              key={`graph-${graphRefreshKey}-${graphData.nodes.length}`}
              ref={graphRef}
              graphData={graphData}
              width={graphDimensions.width}
              height={graphDimensions.height}
              nodeLabel={(node: any) => `${node.name}\n(${node.type})`}
              nodeThreeObject={(node: any) => {
                const sprite = new SpriteText(node.name || node.id);
                sprite.color = node.color || (node.type === "character" ? "#6366f1" : "#22d3ee");
                sprite.textHeight = 6;
                sprite.fontFace = "Arial";
                sprite.fontWeight = "bold";
                sprite.backgroundColor = "rgba(0,0,0,0.6)";
                sprite.padding = 2;
                sprite.borderRadius = 3;
                return sprite;
              }}
              nodeThreeObjectExtend={false}
              linkColor={(link: any) => link.color || "#475569"}
              linkWidth={2}
              linkOpacity={0.6}
              linkDirectionalParticles={3}
              linkDirectionalParticleSpeed={0.004}
              linkDirectionalParticleWidth={2}
              linkDirectionalParticleColor={(link: any) => link.color || "#fff"}
              backgroundColor="#020617" // Obsidian Black
              onNodeClick={handleNodeClick}
              enableNodeDrag={true}
              enableNavigationControls={true}
              showNavInfo={false}
              cooldownTime={3000}
              d3AlphaDecay={0.01}
              d3VelocityDecay={0.3}
              rendererConfig={{ preserveDrawingBuffer: true }}
            />
          ) : (
            <div className="h-full flex items-center justify-center text-slate-700">
              <div className="text-center">
                <div className="text-lg font-medium mb-2">Knowledge Graph Empty</div>
                <div className="text-sm">Load a story to visualize the universe</div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Header - Glassmorphism */}
      <header className="h-14 z-20 border-b border-white/10 bg-slate-950/50 backdrop-blur-md flex items-center justify-between px-6">
        <div className="flex items-center gap-3">
          <Link href="/">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-cyan-500 to-indigo-600 flex items-center justify-center">
              <span className="text-white font-bold text-sm">N</span>
            </div>
          </Link>
          <span className="text-gray-500 text-sm hidden md:inline">| Engine Command Center</span>
          <span className={`text-xs px-2 py-0.5 rounded ${apiStatus === "offline - using mock data" ? "bg-yellow-500/20 text-yellow-400" : "bg-green-500/20 text-green-400"}`}>
            {apiStatus}
          </span>
          {isAnalyzing && (
            <span className="flex items-center gap-2 text-xs px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-400 border border-indigo-500/50 animate-pulse">
              <div className="w-2 h-2 bg-indigo-500 rounded-full" />
              Syncing Brain...
            </span>
          )}
        </div>

        <div className="flex items-center gap-3">
          <TextureButton
            variant="icon"
            size="icon"
            onClick={exportGraph}
            title="Export Graph"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 13a3 3 0 11-6 0 3 3 0 016 0z" />
            </svg>
          </TextureButton>

          {(graphData.nodes.length > 0 || isDemoLoaded) && (
            <TextureButton
              variant="destructive"
              size="sm"
              onClick={resetUniverse}
              disabled={isResetting}
            >
              {isResetting ? "Resetting..." : "Reset Universe"}
            </TextureButton>
          )}
          
          {!isDemoLoaded && (
            <TextureButton
              variant="accent"
              size="sm"
              onClick={loadDemo}
              disabled={isLoading}
            >
              {isLoading ? "Loading..." : "Load Demo Story"}
            </TextureButton>
          )}
          
          <TextureButton
            variant="primary"
            size="sm"
            onClick={analyzeText}
            disabled={isAnalyzing || !editorContent}
          >
            Analyze Text
          </TextureButton>
          
          <TextureButton
            variant="secondary"
            size="sm"
            onClick={getSuggestions}
            disabled={isLoadingSuggestions}
          >
            Suggest Plot
          </TextureButton>
          
          <button 
            onClick={() => setShowRightDrawer(!showRightDrawer)}
            className="p-2 hover:bg-white/10 rounded-full transition-colors"
          >
            <ChevronRight className={`w-5 h-5 transition-transform ${showRightDrawer ? 'rotate-180' : ''}`} />
          </button>
        </div>
      </header>

      {/* Main Layout */}
      <div className="flex-1 flex overflow-hidden z-10 pointer-events-none">
        
        {/* Left Panel: Editor (Collapsible/Floating) */}
        <div className="w-[450px] flex flex-col m-4 rounded-xl border border-white/10 bg-slate-950/80 backdrop-blur-md shadow-2xl overflow-hidden pointer-events-auto">
          {/* Chapter Tabs */}
          <div className="h-12 border-b border-white/10 flex items-center gap-1 px-2 overflow-x-auto bg-slate-950/50">
            {chapters.length > 0 ? (
              chapters.map((chapter) => (
                <button
                  key={chapter.number}
                  onClick={() => switchChapter(chapter.number)}
                  className={`px-3 py-1.5 rounded-lg text-sm whitespace-nowrap transition-colors ${
                    currentChapter === chapter.number
                      ? "bg-indigo-600/20 text-indigo-300 border border-indigo-500/30"
                      : "text-slate-400 hover:text-white hover:bg-white/5"
                  }`}
                >
                  Ch. {chapter.number}
                </button>
              ))
            ) : (
              <span className="text-slate-500 text-sm px-2">Load story to edit</span>
            )}
          </div>

          {/* Monaco Editor */}
          <div className="flex-1">
            <Editor
              height="100%"
              defaultLanguage="markdown"
              theme="vs-dark"
              value={editorContent}
              onChange={(value) => setEditorContent(value || "")}
              options={{
                minimap: { enabled: false },
                fontSize: 14,
                lineHeight: 1.6,
                wordWrap: "on",
                padding: { top: 16 },
                scrollBeyondLastLine: false,
                fontFamily: "var(--font-geist-mono)",
              }}
              className="bg-transparent"
            />
          </div>
        </div>

        {/* Center: Graph (Already Background) */}
        <div className="flex-1 pointer-events-none">
          {/* Floating Tension Arc - Bottom Center */}
          <div className="absolute bottom-6 left-1/2 transform -translate-x-1/2 z-40 w-[420px] bg-slate-950/80 border border-indigo-500/30 rounded-xl shadow-2xl backdrop-blur-md p-4 pointer-events-auto">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-xs font-semibold text-indigo-400 uppercase tracking-wider flex items-center gap-2">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
                </svg>
                Narrative Tension Arc
                <span className="text-slate-500 font-normal normal-case">({tensionModel})</span>
              </h3>
            </div>
            
            <div className="relative">
              <svg width="100%" height="70" viewBox="0 0 380 70" preserveAspectRatio="none">
                <defs>
                  <linearGradient id="tensionGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                    <stop offset="0%" stopColor="#22c55e" />
                    <stop offset="50%" stopColor="#eab308" />
                    <stop offset="100%" stopColor="#f43f5e" />
                  </linearGradient>
                  <linearGradient id="areaGradient" x1="0%" y1="0%" x2="0%" y2="100%">
                    <stop offset="0%" stopColor="rgba(99, 102, 241, 0.3)" />
                    <stop offset="100%" stopColor="rgba(99, 102, 241, 0)" />
                  </linearGradient>
                </defs>
                <polygon points={`10,60 ${generateTensionPath()} 370,60`} fill="url(#areaGradient)" />
                <polyline
                  points={generateTensionPath()}
                  fill="none"
                  stroke="url(#tensionGradient)"
                  strokeWidth="3"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </div>
          </div>
        </div>

        {/* Right Drawer: Context & Chat */}
        <div className={`w-[350px] bg-slate-950/90 border-l border-white/10 backdrop-blur-xl transition-all duration-300 transform ${showRightDrawer ? 'translate-x-0' : 'translate-x-full'} absolute right-0 top-0 bottom-0 pointer-events-auto flex flex-col z-30`}>
          <div className="p-4 border-b border-white/10 flex justify-between items-center">
            <h2 className="font-semibold text-indigo-400">Context & Lore</h2>
            <button onClick={() => setShowRightDrawer(false)} className="text-slate-400 hover:text-white">
              <ChevronRight className="w-5 h-5" />
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-6">
            {/* Selected Entity Info */}
            {selectedNode ? (
              <div className="bg-white/5 rounded-lg p-4 border border-white/10">
                <div className="flex items-center gap-2 mb-3">
                  <div className="w-3 h-3 rounded-full" style={{ backgroundColor: selectedNode.color }} />
                  <h3 className="font-bold text-lg">{selectedNode.name}</h3>
                  <span className="text-xs px-2 py-0.5 rounded-full bg-white/10 text-slate-300 uppercase tracking-wide">
                    {selectedNode.type}
                  </span>
                </div>
                
                {selectedNode.data && (
                  <div className="space-y-2 text-sm">
                    {Object.entries(selectedNode.data).map(([key, value]) => {
                      if (key === 'name' || key === 'relationships') return null;
                      if (!value || (typeof value === 'object' && Object.keys(value).length === 0)) return null;
                      
                      return (
                        <div key={key} className="flex flex-col">
                          <span className="text-slate-500 text-xs uppercase tracking-wider">{key.replace(/_/g, ' ')}</span>
                          <span className="text-slate-200">
                            {typeof value === 'object' ? JSON.stringify(value).replace(/["{}]/g, '').replace(/,/g, ', ') : String(value)}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center text-slate-500 py-8 border border-dashed border-white/10 rounded-lg">
                Select a node in the graph to view details
              </div>
            )}

            {/* AI Suggestions */}
            {suggestions.length > 0 && (
              <div className="space-y-3">
                <h3 className="text-sm font-semibold text-green-400 flex items-center gap-2">
                  <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
                  AI Plot Suggestions
                </h3>
                {suggestions.map((s, i) => (
                  <div 
                    key={i} 
                    className="p-3 bg-green-500/10 border border-green-500/20 rounded-lg text-sm text-green-200 cursor-pointer hover:bg-green-500/20 transition-colors"
                    onClick={() => setEditorContent(editorContent + "\n\n" + s)}
                  >
                    <TypingAnimation text={s} duration={20} className="text-sm font-normal leading-normal" />
                  </div>
                ))}
              </div>
            )}

            {/* RAG Query */}
            <div className="space-y-3 pt-4 border-t border-white/10">
              <h3 className="text-sm font-semibold text-cyan-400">Ask Your Story</h3>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={queryInput}
                  onChange={(e) => setQueryInput(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && queryStory()}
                  placeholder="When did Sarah appear?"
                  className="flex-1 px-3 py-2 bg-slate-900 rounded-lg text-sm text-white placeholder-slate-500 border border-white/10 focus:border-cyan-500 focus:outline-none"
                />
                <button
                  onClick={queryStory}
                  disabled={isQuerying}
                  className="p-2 bg-cyan-600 hover:bg-cyan-500 rounded-lg transition-colors"
                >
                  <ArrowRight className="w-4 h-4" />
                </button>
              </div>
              
              {queryResult && (
                <div className="p-3 bg-cyan-500/10 border border-cyan-500/20 rounded-lg text-sm">
                  <div className="text-cyan-100 mb-2">
                    <TypingAnimation text={queryResult.answer} duration={10} className="text-sm font-normal leading-relaxed text-left" />
                  </div>
                  {queryResult.sources.length > 0 && (
                    <div className="text-xs text-cyan-500/70 mt-2 pt-2 border-t border-cyan-500/20">
                      Source: {queryResult.sources[0]?.source}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Floating Continuity Alerts - Bottom Left */}
        {uniqueContradictions.length > 0 && (
          <div className="absolute bottom-6 left-6 z-50 w-96 max-h-64 overflow-y-auto pointer-events-auto">
            <div className="space-y-2">
              {uniqueContradictions.map((c, i) => (
                <div
                  key={i}
                  className={`p-3 rounded-lg border backdrop-blur-md shadow-lg ${getSeverityColor(c.severity)} animate-in slide-in-from-bottom-5 duration-300`}
                >
                  <div className="font-medium text-sm flex items-center gap-2">
                    <span className="w-2 h-2 bg-current rounded-full animate-pulse" />
                    {c.message}
                  </div>
                  <div className="text-xs opacity-80 mt-1 pl-4">{c.suggestion}</div>
                </div>
              ))}
            </div>
          </div>
        )}
        
      </div>
    </div>
  );
}
