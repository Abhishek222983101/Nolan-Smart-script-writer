import CharacterLoreGallery from "@/components/ui/3d-image-gallery";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { TextureButton } from "@/components/ui/texture-button";

export default function CharacterFeaturePage() {
  return (
    <main className="relative w-full h-screen bg-[#020617]">
      {/* Back Button Overlay */}
      <div className="absolute top-6 right-6 z-30">
        <Link href="/">
          <TextureButton variant="minimal" size="sm" className="gap-2 bg-black/50 backdrop-blur-md border-white/10 text-white hover:bg-white/10">
            <ArrowLeft className="h-4 w-4" />
            Back to HQ
          </TextureButton>
        </Link>
      </div>

      {/* The 3D Gallery Component */}
      <CharacterLoreGallery />
    </main>
  );
}
