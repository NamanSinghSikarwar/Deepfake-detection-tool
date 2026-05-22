import { useEffect, useState } from "react";
import { motion } from "motion/react";

export function AnimatedBackground() {
  const [mousePosition, setMousePosition] = useState({ x: 0, y: 0 });

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      setMousePosition({
        x: e.clientX,
        y: e.clientY,
      });
    };

    window.addEventListener("mousemove", handleMouseMove);
    return () => window.removeEventListener("mousemove", handleMouseMove);
  }, []);

  return (
    <div className="fixed inset-0 overflow-hidden pointer-events-none -z-10 bg-slate-50">
      {/* Dynamic Grid */}
      <div 
        className="absolute inset-0 opacity-10"
        style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%230f172a' fill-opacity='1'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E")`,
        }}
      />
      
      {/* Interactive Glow */}
      <motion.div
        className="absolute w-[600px] h-[600px] rounded-full bg-blue-600/30 blur-[100px] mix-blend-multiply"
        animate={{
          x: mousePosition.x - 300,
          y: mousePosition.y - 300,
        }}
        transition={{
          type: "spring",
          stiffness: 40,
          damping: 30,
          mass: 0.8,
        }}
      />

      {/* Floating Soft Nodes */}
      <FloatingNode delay={0} x="-5%" y="10%" size={300} color="bg-emerald-500/40" duration={20} range={150} />
      <FloatingNode delay={3} x="80%" y="-5%" size={400} color="bg-indigo-500/30" duration={25} range={200} />
      <FloatingNode delay={7} x="60%" y="60%" size={350} color="bg-purple-500/30" duration={22} range={180} />
      <FloatingNode delay={2} x="10%" y="70%" size={450} color="bg-sky-500/30" duration={28} range={220} />
      <FloatingNode delay={5} x="40%" y="30%" size={250} color="bg-amber-400/20" duration={18} range={120} />

      {/* Floating Sharp Particles */}
      {Array.from({ length: 15 }).map((_, i) => (
        <FloatingParticle key={i} index={i} />
      ))}
    </div>
  );
}

function FloatingNode({ 
  delay, x, y, size, color, duration, range 
}: { 
  delay: number; x: string; y: string; size: number; color: string; duration: number; range: number;
}) {
  return (
    <motion.div
      className={`absolute rounded-full blur-[80px] mix-blend-multiply ${color}`}
      style={{ width: size, height: size, left: x, top: y }}
      initial={{ y: 0, x: 0, scale: 1 }}
      animate={{
        y: [0, -range, 0, range, 0],
        x: [0, range, 0, -range, 0],
        scale: [1, 1.2, 0.9, 1.1, 1],
      }}
      transition={{
        duration,
        repeat: Infinity,
        ease: "easeInOut",
        delay,
      }}
    />
  );
}

function FloatingParticle({ index }: { index: number }) {
  // Generate deterministic random-like values based on index
  const startX = `${(index * 17) % 100}%`;
  const startY = `${(index * 23) % 100}%`;
  const size = (index % 3) + 2; // 2px to 4px
  const duration = 10 + (index % 10);
  const delay = index * 0.5;
  const moveY = -100 - (index * 20);

  return (
    <motion.div
      className="absolute bg-blue-600 rounded-full shadow-[0_0_8px_2px_rgba(37,99,235,0.6)]"
      style={{ width: size, height: size, left: startX, top: startY }}
      initial={{ y: 0, opacity: 0 }}
      animate={{
        y: [0, moveY],
        opacity: [0, 1, 1, 0],
      }}
      transition={{
        duration,
        repeat: Infinity,
        ease: "linear",
        delay,
      }}
    />
  );
}