"use client"

import React, { Suspense, useEffect, useMemo, useRef, useState, createContext, useContext } from "react"
import * as THREE from "three"
import { Canvas, useFrame } from "@react-three/fiber"
import { OrbitControls, Environment, Html, Plane, Sphere } from "@react-three/drei"
import { ArrowRight, X, UserCircle, Shield, Zap } from "lucide-react"
import Link from "next/link"
import { TextureButton } from "@/components/ui/texture-button"

/* =========================
   Card Context & Data
   ========================= */

type Card = {
  id: string
  imageUrl: string
  alt: string
  title: string
  role: string
  traits: string[]
}

type CardContextType = {
  selectedCard: Card | null
  setSelectedCard: (card: Card | null) => void
  cards: Card[]
}

const CardContext = createContext<CardContextType | undefined>(undefined)

function useCard() {
  const ctx = useContext(CardContext)
  if (!ctx) throw new Error("useCard must be used within CardProvider")
  return ctx
}

function CardProvider({ children }: { children: React.ReactNode }) {
  const [selectedCard, setSelectedCard] = useState<Card | null>(null)

  // Sci-Fi Character Data
  const cards: Card[] = [
    { id: "c1", imageUrl: "https://images.unsplash.com/photo-1580894742597-87bc8789db3d?w=500&h=500&fit=crop", alt: "Cmdr. Shepard", title: "Cmdr. Shepard", role: "Protagonist", traits: ["N7", "Cybernetics", "Determined"] },
    { id: "c2", imageUrl: "https://images.unsplash.com/photo-1579546929662-711aa81148cf?w=500&h=500&fit=crop", alt: "Dr. Liara T'Soni", title: "Dr. Liara T'Soni", role: "Xenoarchaeologist", traits: ["Biotic", "Intelligent", "Resilient"] },
    { id: "c3", imageUrl: "https://images.unsplash.com/photo-1626285861696-9f0bf5a49c6d?w=500&h=500&fit=crop", alt: "Garrus Vakarian", title: "Garrus Vakarian", role: "Sniper / Tactician", traits: ["Loyal", "Calibrator", "Vigilante"] },
    { id: "c4", imageUrl: "https://images.unsplash.com/photo-1635322966219-b75e59d39b44?w=500&h=500&fit=crop", alt: "Tali'Zorah", title: "Tali'Zorah", role: "Machinist", traits: ["Tech Expert", "Envoy", "Engineer"] },
    { id: "c5", imageUrl: "https://images.unsplash.com/photo-1605806616949-1e87b741c535?w=500&h=500&fit=crop", alt: "Urdnot Wrex", title: "Urdnot Wrex", role: "Battlemaster", traits: ["Warrior", "Leader", "Biotic"] },
    { id: "c6", imageUrl: "https://images.unsplash.com/photo-1506461883276-594a12b11cf3?w=500&h=500&fit=crop", alt: "Mordin Solus", title: "Mordin Solus", role: "Geneticist", traits: ["Scientist", "Quick", "Analytical"] },
    { id: "c7", imageUrl: "https://images.unsplash.com/photo-1580894732933-09635d70c72b?w=500&h=500&fit=crop", alt: "Legion", title: "Legion", role: "Geth Platform", traits: ["Synthetic", "Sniper", "Consensus"] },
    { id: "c8", imageUrl: "https://images.unsplash.com/photo-1536697246787-1f7ae568d89a?w=500&h=500&fit=crop", alt: "Thane Krios", title: "Thane Krios", role: "Assassin", traits: ["Spiritual", "Precise", "Dying"] },
  ]

  return (
    <CardContext.Provider value={{ selectedCard, setSelectedCard, cards }}>
      {children}
    </CardContext.Provider>
  )
}

/* =========================
   Starfield Background
   ========================= */

function StarfieldBackground() {
  const mountRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!mountRef.current) return
    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 2000)
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
    renderer.setSize(window.innerWidth, window.innerHeight)
    renderer.setPixelRatio(window.devicePixelRatio)
    renderer.setClearColor(0x020617, 1) // Neon Obsidian BG
    mountRef.current.appendChild(renderer.domElement)

    const starsGeometry = new THREE.BufferGeometry()
    const starsCount = 8000
    const positions = new Float32Array(starsCount * 3)
    const colors = new Float32Array(starsCount * 3)
    const colorPalette = [new THREE.Color("#6366f1"), new THREE.Color("#ffffff"), new THREE.Color("#31b8c6")]

    for (let i = 0; i < starsCount; i++) {
      positions[i * 3] = (Math.random() - 0.5) * 2000
      positions[i * 3 + 1] = (Math.random() - 0.5) * 2000
      positions[i * 3 + 2] = (Math.random() - 0.5) * 2000
      const color = colorPalette[Math.floor(Math.random() * colorPalette.length)]
      colors[i * 3] = color.r
      colors[i * 3 + 1] = color.g
      colors[i * 3 + 2] = color.b
    }
    starsGeometry.setAttribute("position", new THREE.BufferAttribute(positions, 3))
    starsGeometry.setAttribute("color", new THREE.BufferAttribute(colors, 3))
    const starsMaterial = new THREE.PointsMaterial({ size: 0.8, sizeAttenuation: true, vertexColors: true })
    const stars = new THREE.Points(starsGeometry, starsMaterial)
    scene.add(stars)

    camera.position.z = 10
    let animationId = 0
    const animate = () => {
      animationId = requestAnimationFrame(animate)
      stars.rotation.y += 0.0002
      renderer.render(scene, camera)
    }
    animate()

    const handleResize = () => {
      camera.aspect = window.innerWidth / window.innerHeight
      camera.updateProjectionMatrix()
      renderer.setSize(window.innerWidth, window.innerHeight)
    }
    window.addEventListener("resize", handleResize)

    return () => {
      window.removeEventListener("resize", handleResize)
      cancelAnimationFrame(animationId)
      if (mountRef.current && renderer.domElement) mountRef.current.removeChild(renderer.domElement)
      renderer.dispose()
    }
  }, [])
  return <div ref={mountRef} className="fixed top-0 left-0 w-full h-full z-0 bg-obsidian" />
}

/* =========================
   Floating Card
   ========================= */

function FloatingCard({ card, position }: { card: Card; position: any }) {
  const groupRef = useRef<THREE.Group>(null)
  const [hovered, setHovered] = useState(false)
  const { setSelectedCard } = useCard()

  useFrame(({ camera }) => {
    if (groupRef.current) groupRef.current.lookAt(camera.position)
  })

  return (
    <group ref={groupRef} position={[position.x, position.y, position.z]}>
      <Plane args={[4.5, 6]} onClick={(e) => { e.stopPropagation(); setSelectedCard(card) }} onPointerOver={() => setHovered(true)} onPointerOut={() => setHovered(false)}>
        <meshBasicMaterial transparent opacity={0} />
      </Plane>
      <Html transform distanceFactor={12} position={[0, 0, 0.01]} style={{ transition: "all 0.3s ease", transform: hovered ? "scale(1.15)" : "scale(1)", pointerEvents: "none" }}>
        <div className={`w-48 h-64 rounded-xl overflow-hidden p-1 bg-gradient-to-b from-white/10 to-black/60 backdrop-blur-md border ${hovered ? 'border-indigo-500/50 shadow-[0_0_30px_rgba(99,102,241,0.3)]' : 'border-white/10 shadow-2xl'}`}>
          <div className="relative h-full w-full rounded-lg overflow-hidden">
             <img src={card.imageUrl} alt={card.alt} className="absolute inset-0 h-full w-full object-cover" />
             <div className="absolute inset-0 bg-gradient-to-t from-black/90 via-black/20 to-transparent"></div>
             <div className="absolute bottom-0 left-0 p-4">
                <p className="text-indigo-400 text-xs font-bold uppercase tracking-wider">{card.role}</p>
                <h3 className="text-white text-lg font-bold truncate">{card.title}</h3>
             </div>
          </div>
        </div>
      </Html>
    </group>
  )
}

/* =========================
   Card Modal
   ========================= */

function CardModal() {
  const { selectedCard, setSelectedCard } = useCard()
  if (!selectedCard) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm" onClick={() => setSelectedCard(null)}>
      <div className="relative max-w-2xl w-full mx-4 bg-zinc-900/90 border border-indigo-500/30 rounded-2xl overflow-hidden shadow-[0_0_50px_rgba(99,102,241,0.2)] flex" onClick={(e) => e.stopPropagation()}>
        <div className="w-2/5 relative h-96 hidden md:block">
           <img src={selectedCard.imageUrl} alt={selectedCard.alt} className="absolute inset-0 h-full w-full object-cover" />
           <div className="absolute inset-0 bg-gradient-to-r from-transparent to-zinc-900/90"></div>
        </div>
        <div className="w-full md:w-3/5 p-8 flex flex-col justify-center relative">
            <button onClick={() => setSelectedCard(null)} className="absolute top-4 right-4 text-white/50 hover:text-white transition-colors"><X className="w-6 h-6" /></button>
            <div className="mb-2 flex items-center gap-2">
                <UserCircle className="w-5 h-5 text-indigo-400" />
                <span className="text-indigo-400 font-bold uppercase tracking-wider text-sm">{selectedCard.role}</span>
            </div>
            <h2 className="text-4xl font-bold text-white mb-6">{selectedCard.title}</h2>
            <div className="space-y-4 mb-8">
                <h4 className="text-white/70 text-sm uppercase tracking-wider font-semibold flex items-center gap-2"><Zap className="w-4 h-4"/> Detected Traits</h4>
                <div className="flex flex-wrap gap-2">
                    {selectedCard.traits.map((trait, i) => (
                        <span key={i} className="px-3 py-1 rounded-full bg-indigo-500/20 text-indigo-300 text-sm border border-indigo-500/30">{trait}</span>
                    ))}
                </div>
            </div>
             <Link href="/engine">
                <TextureButton variant="accent" className="w-full justify-center gap-2">
                    Analyze in Graph <ArrowRight className="w-4 h-4" />
                </TextureButton>
             </Link>
        </div>
      </div>
    </div>
  )
}

/* =========================
   Card Galaxy & Main Component
   ========================= */

function CardGalaxy() {
  const { cards } = useCard()
  const cardPositions = useMemo(() => {
    const positions = []
    const numCards = cards.length
    const goldenRatio = (1 + Math.sqrt(5)) / 2
    for (let i = 0; i < numCards; i++) {
      const y = 1 - (i / (numCards - 1)) * 2
      const radiusAtY = Math.sqrt(1 - y * y)
      const theta = (2 * Math.PI * i) / goldenRatio
      const radius = 10 + (i % 2) * 4
      positions.push({ x: Math.cos(theta) * radiusAtY * radius, y: y * radius, z: Math.sin(theta) * radiusAtY * radius })
    }
    return positions
  }, [cards.length])

  return (
    <>
      <ambientLight intensity={0.2} />
      <pointLight position={[10, 10, 10]} intensity={0.8} color="#6366f1" />
      <pointLight position={[-10, -10, -10]} intensity={0.5} color="#31b8c6" />
      {cards.map((card, i) => <FloatingCard key={card.id} card={card} position={cardPositions[i]} />)}
    </>
  )
}

export default function CharacterLoreGallery() {
  return (
    <CardProvider>
      <div className="w-full h-screen relative overflow-hidden bg-obsidian">
        <StarfieldBackground />
        <Canvas camera={{ position: [0, 0, 20], fov: 50 }} className="absolute inset-0 z-10" onCreated={({ gl }) => { gl.domElement.style.pointerEvents = "auto" }}>
          <Suspense fallback={null}>
            <CardGalaxy />
            <OrbitControls enablePan={false} enableZoom={true} minDistance={10} maxDistance={40} autoRotate autoRotateSpeed={0.3} zoomSpeed={0.8} />
          </Suspense>
        </Canvas>
        <CardModal />
        <div className="absolute top-6 left-6 z-20 pointer-events-none">
          <h1 className="text-4xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-white to-indigo-200">Character Lore Galaxy</h1>
          <p className="text-indigo-200/70 mt-2 flex items-center gap-2"><Shield className="w-4 h-4"/> Exploring Neuro-Symbolic Entities</p>
        </div>
      </div>
    </CardProvider>
  )
}
