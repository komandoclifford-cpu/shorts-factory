import React, { useMemo } from "react";
import * as THREE from "three";
import { interpolate } from "remotion";
import type { LightMood } from "../types";
import { InkedBox, InkedCloud, InkedCylinder, InkedSign, InkedSphere } from "./InkedProps";
import { SkyDome } from "./InkedWorld";
import { createStylizedMaterial, type MoodPalette } from "./lighting";

interface Ep001AirlineWorldProps {
  scene: string;
  sceneFrame: number;
  frame: number;
  mood: LightMood;
  palette: MoodPalette;
}

/** Stylized inked brushed-metal commercial jet parked outside terminal or flying */
const StylizedJet: React.FC<{
  position: [number, number, number];
  rotation?: [number, number, number];
  scale?: number;
  mood: LightMood;
}> = ({ position, rotation = [0, 0, 0], scale = 1, mood }) => (
  <group position={position} rotation={rotation} scale={scale}>
    {/* Brushed aluminum fuselage */}
    <InkedCylinder
      args={[0.55, 0.55, 5.2, 12]}
      rotation={[0, 0, Math.PI * 0.5]}
      color="#EFF3FA"
      mood={mood}
      inkThickness={0.04}
      texture="brushed_metal"
    />
    {/* Nose cone */}
    <InkedSphere radius={0.55} detail={1} position={[2.6, 0, 0]} color="#EFF3FA" mood={mood} inkThickness={0.04} />
    {/* Cockpit glass strip */}
    <InkedBox args={[0.55, 0.24, 0.72]} position={[2.32, 0.22, 0]} color="#2F4A78" mood={mood} inkThickness={0.02} />
    {/* Airline red & blue cheatline stripe */}
    <InkedBox args={[4.4, 0.14, 1.12]} position={[0.1, 0.04, 0]} color="#D9423E" mood={mood} inkThickness={0.01} showEdges={false} />
    <InkedBox args={[4.4, 0.12, 1.13]} position={[0.1, -0.09, 0]} color="#2C5FA8" mood={mood} inkThickness={0.01} showEdges={false} />
    {/* Swept wings */}
    <InkedBox args={[1.35, 0.12, 5.8]} position={[0.2, -0.15, 0]} rotation={[0, 0.22, 0]} color="#DCE3F0" mood={mood} inkThickness={0.035} texture="brushed_metal" />
    {/* Jet engines */}
    <InkedCylinder args={[0.24, 0.24, 0.95, 10]} position={[0.5, -0.38, 1.45]} rotation={[0, 0, Math.PI * 0.5]} color="#485678" mood={mood} inkThickness={0.025} texture="brushed_metal" />
    <InkedCylinder args={[0.24, 0.24, 0.95, 10]} position={[0.5, -0.38, -1.45]} rotation={[0, 0, Math.PI * 0.5]} color="#485678" mood={mood} inkThickness={0.025} texture="brushed_metal" />
    {/* Tail fin */}
    <InkedBox args={[1.05, 1.45, 0.12]} position={[-2.2, 0.95, 0]} rotation={[0, 0, 0.24]} color="#2C5FA8" mood={mood} inkThickness={0.035} />
    <InkedBox args={[0.7, 0.1, 2.2]} position={[-2.35, 0.22, 0]} color="#DCE3F0" mood={mood} inkThickness={0.025} />
  </group>
);

/** 2D inked cartoon canvas card for secondary story characters (Stunned Stranger / Sweating Exec) */
const SecondaryCharacterCard: React.FC<{
  kind: "stranger" | "exec";
  position: [number, number, number];
  size: [number, number];
  frame: number;
}> = ({ kind, position, size, frame }) => {
  const tex = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = 420;
    c.height = 680;
    const ctx = c.getContext("2d")!;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";

    const cx = 210;
    if (kind === "stranger") {
      // Expressive stunned 2D silhouette stranger at the airport gate
      ctx.fillStyle = "#2E3558";
      ctx.strokeStyle = "#16121C";
      ctx.lineWidth = 11;
      // Legs
      ctx.beginPath();
      ctx.moveTo(cx - 28, 430);
      ctx.lineTo(cx - 38, 635);
      ctx.moveTo(cx + 28, 430);
      ctx.lineTo(cx + 38, 635);
      ctx.stroke();
      // Torso silhouette
      ctx.beginPath();
      ctx.roundRect(cx - 66, 255, 132, 185, 36);
      ctx.fill();
      ctx.stroke();
      // Raised stunned hands
      ctx.beginPath();
      ctx.moveTo(cx - 62, 290);
      ctx.quadraticCurveTo(cx - 125, 260, cx - 105, 190);
      ctx.moveTo(cx + 62, 290);
      ctx.quadraticCurveTo(cx + 125, 260, cx + 105, 190);
      ctx.stroke();
      // Head
      ctx.beginPath();
      ctx.arc(cx, 170, 74, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      // Wide shocked white cartoon eyes + jaw drop
      for (const d of [-1, 1]) {
        ctx.fillStyle = "#FFFFFF";
        ctx.beginPath();
        ctx.ellipse(cx + d * 26, 158, 16, 21, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = "#16121C";
        ctx.beginPath();
        ctx.arc(cx + d * 26, 158, 5, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.ellipse(cx, 206, 18, 22, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    } else {
      // Sweating panicked airline executive in navy suit & crimson tie
      ctx.strokeStyle = "#16121C";
      ctx.lineWidth = 11;
      // Suit shoulders
      ctx.fillStyle = "#313B5E";
      ctx.beginPath();
      ctx.roundRect(cx - 98, 260, 196, 230, 40);
      ctx.fill();
      ctx.stroke();
      // White shirt V & red tie
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.moveTo(cx - 32, 260);
      ctx.lineTo(cx, 355);
      ctx.lineTo(cx + 32, 260);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#D93838";
      ctx.beginPath();
      ctx.moveTo(cx - 12, 275);
      ctx.lineTo(cx + 12, 275);
      ctx.lineTo(cx + 18, 390);
      ctx.lineTo(cx, 420);
      ctx.lineTo(cx - 18, 390);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      // Head
      ctx.fillStyle = "#F7D3B8";
      ctx.beginPath();
      ctx.arc(cx, 172, 78, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      // Receding grey executive hair sides
      ctx.fillStyle = "#7D859B";
      ctx.beginPath();
      ctx.arc(cx - 70, 145, 22, 0, Math.PI * 2);
      ctx.arc(cx + 70, 145, 22, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      // Panicked eyes & furrowed brows
      for (const d of [-1, 1]) {
        ctx.fillStyle = "#FFFFFF";
        ctx.beginPath();
        ctx.ellipse(cx + d * 28, 162, 16, 19, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = "#16121C";
        ctx.beginPath();
        ctx.arc(cx + d * 28, 164, 5, 0, Math.PI * 2);
        ctx.fill();
        ctx.beginPath();
        ctx.moveTo(cx + d * 12, 134);
        ctx.lineTo(cx + d * 46, 144);
        ctx.stroke();
      }
      // Wavy stressed mouth
      ctx.beginPath();
      ctx.moveTo(cx - 28, 212);
      ctx.bezierCurveTo(cx - 10, 196, cx + 10, 226, cx + 28, 206);
      ctx.stroke();
      // Big cartoon sweat drops!
      ctx.fillStyle = "#7CD4FF";
      ctx.lineWidth = 6;
      for (const [sx, sy] of [
        [cx + 68, 118],
        [cx - 72, 128],
      ]) {
        ctx.beginPath();
        ctx.moveTo(sx, sy - 22);
        ctx.bezierCurveTo(sx + 16, sy, sx + 16, sy + 18, sx, sy + 18);
        ctx.bezierCurveTo(sx - 16, sy + 18, sx - 16, sy, sx, sy - 22);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      }
    }

    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.needsUpdate = true;
    return t;
  }, [kind]);

  const jitterX = kind === "exec" ? Math.sin(frame * 1.1) * 0.025 : 0;

  return (
    <mesh position={[position[0] + jitterX, position[1], position[2]]}>
      <planeGeometry args={size} />
      <meshBasicMaterial map={tex} transparent alphaTest={0.14} depthWrite={true} fog={false} side={THREE.DoubleSide} />
    </mesh>
  );
};

/** Canadian red maple leaf roadside sign (Beat 5b) */
const CanadaMapleSign: React.FC<{ position: [number, number, number]; mood: LightMood }> = ({
  position,
  mood,
}) => {
  const tex = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = 400;
    c.height = 300;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "#FFFDF9";
    ctx.beginPath();
    ctx.roundRect(10, 10, 380, 280, 20);
    ctx.fill();
    ctx.fillStyle = "#E03131";
    ctx.fillRect(16, 16, 72, 268);
    ctx.fillRect(312, 16, 72, 268);

    // Bold red stylized maple leaf center
    ctx.save();
    ctx.translate(200, 130);
    ctx.fillStyle = "#E03131";
    ctx.strokeStyle = "#16121C";
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(0, -72);
    ctx.lineTo(18, -32);
    ctx.lineTo(54, -44);
    ctx.lineTo(36, -6);
    ctx.lineTo(68, 12);
    ctx.lineTo(28, 32);
    ctx.lineTo(34, 52);
    ctx.lineTo(8, 44);
    ctx.lineTo(8, 72);
    ctx.lineTo(-8, 72);
    ctx.lineTo(-8, 44);
    ctx.lineTo(-34, 52);
    ctx.lineTo(-28, 32);
    ctx.lineTo(-68, 12);
    ctx.lineTo(-36, -6);
    ctx.lineTo(-54, -44);
    ctx.lineTo(-18, -32);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.restore();

    ctx.fillStyle = "#16121C";
    ctx.font = "900 44px 'Arial Black', sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("CANADA", 200, 256);

    ctx.strokeStyle = "#16121C";
    ctx.lineWidth = 14;
    ctx.beginPath();
    ctx.roundRect(10, 10, 380, 280, 20);
    ctx.stroke();

    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.needsUpdate = true;
    return t;
  }, []);

  return (
    <group position={position}>
      <InkedCylinder args={[0.08, 0.09, 2.8, 8]} position={[0, 1.4, 0]} color="#6E523E" mood={mood} texture="wood" inkThickness={0.025} />
      <mesh position={[0, 2.55, 0.12]}>
        <planeGeometry args={[2.1, 1.55]} />
        <meshBasicMaterial map={tex} transparent alphaTest={0.08} fog={false} />
      </mesh>
    </group>
  );
};

/** Plush First-Class Cabin Seat (reused in Beat 3 sunny & Beat 7 night-blue) */
const FirstClassSeat: React.FC<{
  position: [number, number, number];
  mood: LightMood;
  seatLabel: string;
}> = ({ position, mood, seatLabel }) => (
  <group position={position}>
    {/* Seat base cushion */}
    <InkedBox args={[1.38, 0.45, 1.15]} position={[0, 0.45, 0]} color="#3A5488" mood={mood} texture="leather" inkThickness={0.04} />
    {/* Tall reclining backrest */}
    <InkedBox args={[1.36, 1.55, 0.34]} position={[0, 1.38, -0.44]} rotation={[-0.12, 0, 0]} color="#42609C" mood={mood} texture="leather" inkThickness={0.04} />
    {/* Cream headrest pillow */}
    <InkedBox args={[0.92, 0.38, 0.22]} position={[0, 1.98, -0.32]} color="#F5ECD8" mood={mood} texture="plaster" inkThickness={0.03} />
    {/* Wood & leather armrests */}
    <InkedBox args={[0.22, 0.65, 1.1]} position={[-0.76, 0.72, 0]} color="#7D5234" mood={mood} texture="wood" inkThickness={0.03} />
    <InkedBox args={[0.22, 0.65, 1.1]} position={[0.76, 0.72, 0]} color="#7D5234" mood={mood} texture="wood" inkThickness={0.03} />
    {/* Seat number badge */}
    <InkedSign text={seatLabel} bg="#233254" fg="#FFD43B" border="#16121C" size={[0.52, 0.24]} position={[0, 2.28, -0.25]} />
  </group>
);

/**
 * Complete 8-Beat 3D World System for EP001 (Steve Rothstein Unlimited Airline Pass).
 * Mounts ONLY the active beat's richly textured inked set for crisp framing & fast renders.
 */
export const Ep001AirlineWorld: React.FC<Ep001AirlineWorldProps> = ({
  scene,
  sceneFrame,
  frame,
  mood,
  palette,
}) => {
  const airportFloorMat = useMemo(
    () => createStylizedMaterial("#EAE4DA", mood, { texture: "airport_tile", texRepeat: [8, 8] }),
    [mood]
  );
  const cabinCarpetMat = useMemo(
    () => createStylizedMaterial("#384B78", mood, { texture: "carpet", texRepeat: [6, 6] }),
    [mood]
  );
  const parisFloorMat = useMemo(
    () => createStylizedMaterial("#C5C2CE", mood, { texture: "cobblestone", texRepeat: [6, 8] }),
    [mood]
  );
  const woodDeckMat = useMemo(
    () => createStylizedMaterial("#C89660", mood, { texture: "wood", texRepeat: [5, 5] }),
    [mood]
  );

  // Beat 1 "$21M" crash-in spring animation (lands at f76 "twenty-one million")
  const slamT = interpolate(sceneFrame, [70, 77, 81], [0, 1.1, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const slamY = interpolate(sceneFrame, [70, 77], [6.4, 2.95], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Beat 4 spinning odometer counter (reaches 10,000 FLIGHTS right on "ten thousand flights" f543-f570, sceneFrame 65-92)
  const flightCount = Math.min(
    10000,
    Math.round(interpolate(sceneFrame, [8, 86], [450, 10000], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) / 50) * 50
  );

  // Beat 8b giant red REVOKED rubber stamp slam (lands at f1441 "cancel", sceneFrame 35)
  const stampScale = interpolate(sceneFrame, [32, 37, 41], [3.6, 0.92, 1.0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const showStamp = sceneFrame >= 32;

  return (
    <group>
      <SkyDome palette={palette} />
      <fog attach="fog" args={[palette.skyHorizon, palette.fogNear, palette.fogFar]} />
      <hemisphereLight args={[palette.hemiSky, palette.hemiGround, palette.hemiIntensity]} />
      <directionalLight position={palette.sunPos} color={palette.sunColor} intensity={palette.sunIntensity} />

      {/* Warm spotlight accent during Beats 7-8 deep night-blue detective reveal */}
      {mood === "night" && (
        <pointLight position={[0.4, 3.8, 2.2]} color="#FFD27D" intensity={5.2} distance={14} decay={1.6} />
      )}

      {/* ================= BEAT 1: SUNLIT AIRPORT TERMINAL + $21M CRASH ================= */}
      {scene === "beat1_terminal" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -4]} material={airportFloorMat}>
            <planeGeometry args={[36, 36]} />
          </mesh>
          {/* Runway tarmac outside panoramic window */}
          <InkedBox args={[40, 0.1, 18]} position={[0, -0.05, -15]} color="#6E748C" mood={mood} inkThickness={0} texture="plaster" />
          {/* Stylized commercial jet parked outside terminal window */}
          <StylizedJet position={[0.5, 1.35, -10.5]} rotation={[0, -0.25, 0]} scale={1.18} mood={mood} />
          {/* Fluffy inked clouds outside */}
          <InkedCloud position={[-4.5 + frame * 0.012, 7.2, -22]} scale={1.25} mood={mood} />
          <InkedCloud position={[4.8 + frame * 0.008, 8.0, -25]} scale={1.4} mood={mood} />

          {/* Terminal panoramic window pillars & upper soffit */}
          <InkedBox args={[0.55, 7.0, 0.65]} position={[-3.8, 3.5, -5.2]} color="#D8DDE8" mood={mood} texture="brushed_metal" inkThickness={0.04} />
          <InkedBox args={[0.55, 7.0, 0.65]} position={[3.8, 3.5, -5.2]} color="#D8DDE8" mood={mood} texture="brushed_metal" inkThickness={0.04} />
          <InkedBox args={[14, 1.2, 0.8]} position={[0, 6.2, -5.2]} color="#334570" mood={mood} texture="brushed_metal" inkThickness={0.04} />
          <InkedBox args={[14, 0.9, 0.5]} position={[0, 0.45, -5.2]} color="#C8D0E0" mood={mood} texture="plaster" inkThickness={0.03} />

          {/* Overhead airport departure board */}
          <InkedSign text="FIRST CLASS • GATE A1" bg="#1E2B4D" fg="#FFD43B" border="#16121C" size={[2.75, 0.58]} position={[0, 4.55, -4.6]} />

          {/* Giant 3D "$21M" numbers crashing down behind jet/window */}
          {sceneFrame >= 70 && (
            <InkedSign
              text="$21M"
              subtext="ONE TICKET"
              bg="#E03131"
              fg="#FFD43B"
              border="#16121C"
              size={[2.45, 1.25]}
              position={[0.1, slamY, -2.5]}
              rotation={[0, 0, -0.04]}
              scale={slamT}
            />
          )}
        </group>
      )}

      {/* ================= BEAT 2: RETRO 1987 AIRLINE COUNTER + $250,000 ================= */}
      {scene === "beat2_counter" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -2]} material={airportFloorMat}>
            <planeGeometry args={[26, 26]} />
          </mesh>
          <InkedBox args={[16, 8, 0.4]} position={[0, 4, -5.2]} color="#EFE0C6" mood={mood} texture="plaster" texRepeat={[4, 2]} inkThickness={0.04} />
          <InkedBox args={[5.8, 1.28, 1.35]} position={[0, 0.64, -1.8]} color="#B87D4B" mood={mood} texture="wood" texRepeat={[3, 1]} inkThickness={0.045} />
          <InkedBox args={[6.0, 0.14, 1.5]} position={[0, 1.32, -1.8]} color="#F2E4CE" mood={mood} texture="plaster" inkThickness={0.03} />

          {/* Retro 1987 CRT check-in computer */}
          <InkedBox args={[0.68, 0.58, 0.55]} position={[-1.15, 1.68, -1.85]} color="#E6DEC8" mood={mood} texture="plaster" inkThickness={0.03} />
          <InkedBox args={[0.52, 0.42, 0.08]} position={[-1.15, 1.7, -1.55]} color="#42C87A" mood={mood} emissive="#2BB866" emissiveIntensity={0.4} inkThickness={0.02} />

          {/* Stacked green cash & shiny golden UNLIMITED pass on counter */}
          <InkedBox args={[0.72, 0.26, 0.4]} position={[-0.15, 1.52, -1.45]} color="#4BB862" mood={mood} inkThickness={0.025} />
          <InkedBox args={[0.88, 0.08, 0.52]} position={[0.85, 1.44, -1.42]} rotation={[0, -0.18, 0]} color="#FFD43B" mood={mood} emissive="#FFBA08" emissiveIntensity={0.35} inkThickness={0.025} />

          {/* Retro 1987 Airline Wall Banner */}
          <InkedSign text="1987 • LIFETIME PASS" subtext="UNLIMITED FIRST CLASS" bg="#23417A" fg="#FFFFFF" border="#D93838" size={[3.15, 0.98]} position={[0, 4.15, -4.8]} />

          {/* Pop-up "$250,000" 3D badge */}
          {sceneFrame >= 92 && (
            <InkedSign
              text="$250,000"
              subtext="UNLIMITED"
              bg="#37B24D"
              fg="#FFFFFF"
              border="#16121C"
              size={[2.25, 1.02]}
              position={[0.25, 2.75, -1.35]}
              rotation={[0, 0, 0.05]}
              scale={interpolate(sceneFrame, [92, 99, 103], [0.2, 1.08, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}
            />
          )}
        </group>
      )}

      {/* ================= BEAT 3: PLUSH FIRST-CLASS CABIN + "+1 FREE" ================= */}
      {scene === "beat3_cabin" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -1]} material={cabinCarpetMat}>
            <planeGeometry args={[14, 18]} />
          </mesh>
          <InkedBox args={[10, 6.4, 0.4]} position={[0, 3.2, -3.4]} color="#E6EAF2" mood={mood} texture="brushed_metal" texRepeat={[4, 2]} inkThickness={0.04} />
          <InkedBox args={[9.2, 0.9, 1.4]} position={[0, 4.9, -2.8]} color="#F4F6FA" mood={mood} texture="plaster" inkThickness={0.04} />

          {/* 3 Oval sunny sky cabin windows */}
          {[-1.85, 0, 1.85].map((wx, i) => (
            <group key={i} position={[wx, 3.0, -3.12]}>
              <InkedCylinder args={[0.55, 0.55, 0.14, 16]} rotation={[Math.PI * 0.5, 0, 0]} color="#48A8F0" mood={mood} emissive="#64C2FF" emissiveIntensity={0.35} inkThickness={0.045} />
              <InkedSphere radius={0.2} position={[0.14 - (frame % 90) * 0.004, -0.06, 0.08]} color="#FFFFFF" mood={mood} inkThickness={0.015} />
            </group>
          ))}

          {/* Plush leather Seat 1A (Pip) & Seat 1B (Companion) tightly framed for 9:16 */}
          <FirstClassSeat position={[-0.82, 0, -1.15]} mood={mood} seatLabel="1A" />
          <FirstClassSeat position={[0.88, 0, -1.15]} mood={mood} seatLabel="1B" />

          {/* Pop-up "+1 FREE" Companion Pass badge landing on Seat 1B */}
          {sceneFrame >= 68 && (
            <InkedSign
              text="+1 FREE"
              subtext="COMPANION PASS"
              bg="#FFD43B"
              fg="#16121C"
              border="#16121C"
              size={[1.65, 0.82]}
              position={[0.78, 1.68 + Math.sin(frame * 0.2) * 0.05, -0.18]}
              rotation={[0, 0, -0.06]}
              scale={interpolate(sceneFrame, [68, 75, 79], [0.2, 1.1, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}
            />
          )}
        </group>
      )}

      {/* ================= BEAT 4: STYLIZED 3D GLOBE + ZIPPING JET + 10,000 FLIGHTS ================= */}
      {scene === "beat4_globe" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -2]} material={airportFloorMat}>
            <planeGeometry args={[28, 28]} />
          </mesh>
          <InkedCloud position={[-3.4, 6.2, -16]} scale={1.0} mood={mood} />
          <InkedCloud position={[3.6, 6.6, -18]} scale={1.15} mood={mood} />

          {/* Rotating painted cartoon 3D Globe framed comfortably beside Pip */}
          <group position={[0.38, 2.25, -2.1]} rotation={[0.22, frame * 0.025, 0.1]}>
            <InkedSphere
              radius={1.15}
              uvSphere
              color="#FFFFFF"
              mood={mood}
              texture="globe_map"
              texRepeat={[1, 1]}
              inkThickness={0.055}
            />
            {Array.from({ length: 16 }).map((_, i) => {
              const ang = (i / 16) * Math.PI * 2;
              const r = 1.32;
              return (
                <InkedBox
                  key={i}
                  args={[0.18, 0.07, 0.07]}
                  position={[Math.cos(ang) * r, Math.sin(ang * 2) * 0.52, Math.sin(ang) * r]}
                  rotation={[0, -ang, Math.cos(ang * 2) * 0.5]}
                  color="#F03E3E"
                  mood={mood}
                  emissive="#FF4D4D"
                  emissiveIntensity={0.4}
                  inkThickness={0.015}
                  showEdges={false}
                />
              );
            })}
            <StylizedJet
              position={[
                Math.cos(frame * 0.14) * 1.52,
                Math.sin(frame * 0.28) * 0.56,
                Math.sin(frame * 0.14) * 1.52,
              ]}
              rotation={[0, -frame * 0.14 + Math.PI * 0.5, 0.25]}
              scale={0.18}
              mood={mood}
            />
          </group>
          <InkedCylinder args={[0.14, 0.4, 0.85, 10]} position={[0.38, 0.42, -2.1]} color="#D4A038" mood={mood} texture="brushed_metal" inkThickness={0.03} />

          {/* Spinning odometer counter badge cleanly inside 9:16 */}
          <InkedSign
            text={`${flightCount.toLocaleString()} FLIGHTS`}
            subtext="10,000,000 MILES"
            bg="#1E2B4D"
            fg="#FFD43B"
            border="#F03E3E"
            size={[2.65, 0.96]}
            position={[0.05, 4.1, -1.7]}
          />
        </group>
      )}

      {/* ================= BEAT 5A: PARIS CAFE + INKED EIFFEL TOWER ================= */}
      {scene === "beat5a_paris" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -4]} material={parisFloorMat}>
            <planeGeometry args={[32, 32]} />
          </mesh>
          <InkedCloud position={[-3.2, 7.2, -18]} scale={1.0} mood={mood} />
          <InkedCloud position={[3.4, 6.6, -20]} scale={1.15} mood={mood} />

          {/* Stylized inked Eiffel Tower rising cleanly in background */}
          <group position={[0.72, 0, -11.2]}>
            <InkedBox args={[0.55, 3.2, 0.55]} position={[-1.15, 1.5, 0]} rotation={[0, 0, -0.22]} color="#6A6F8C" mood={mood} texture="brushed_metal" inkThickness={0.04} />
            <InkedBox args={[0.55, 3.2, 0.55]} position={[1.15, 1.5, 0]} rotation={[0, 0, 0.22]} color="#6A6F8C" mood={mood} texture="brushed_metal" inkThickness={0.04} />
            <InkedBox args={[3.1, 0.36, 1.1]} position={[0, 3.0, 0]} color="#7D83A3" mood={mood} inkThickness={0.04} />
            <InkedBox args={[1.9, 2.4, 0.8]} position={[0, 4.3, 0]} color="#6A6F8C" mood={mood} texture="brushed_metal" inkThickness={0.04} />
            <InkedBox args={[2.2, 0.32, 0.9]} position={[0, 5.5, 0]} color="#7D83A3" mood={mood} inkThickness={0.04} />
            <InkedCylinder args={[0.12, 0.72, 4.2, 4]} position={[0, 7.7, 0]} rotation={[0, Math.PI * 0.25, 0]} color="#6A6F8C" mood={mood} inkThickness={0.04} />
          </group>

          <InkedCylinder args={[0.78, 0.78, 0.12, 14]} position={[0.78, 1.02, -0.95]} color="#B87E4E" mood={mood} texture="wood" inkThickness={0.03} />
          <InkedCylinder args={[0.1, 0.14, 1.02, 8]} position={[0.78, 0.51, -0.95]} color="#393D56" mood={mood} inkThickness={0.02} />
          <InkedSign text="PARIS • LUNCH" bg="#223564" fg="#FFFFFF" border="#E03131" size={[2.2, 0.72]} position={[0.0, 3.85, -2.5]} />
        </group>
      )}

      {/* ================= BEAT 5B: CANADA + MAPLE LEAF SIGN ================= */}
      {scene === "beat5b_canada" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -4]} material={woodDeckMat}>
            <planeGeometry args={[28, 28]} />
          </mesh>
          <InkedCloud position={[2.8, 6.8, -18]} scale={1.1} mood={mood} />
          {[-2.4, -1.2, 2.5].map((px, i) => (
            <group key={i} position={[px, 0, -6.8 - i * 1.4]}>
              <InkedCylinder args={[0.16, 0.22, 1.4, 8]} position={[0, 0.7, 0]} color="#7D543C" mood={mood} texture="wood" inkThickness={0.03} />
              <InkedCylinder args={[0.05, 1.15, 2.4, 7]} position={[0, 2.4, 0]} color="#3F9E58" mood={mood} inkThickness={0.045} />
              <InkedCylinder args={[0.05, 0.88, 1.9, 7]} position={[0, 3.6, 0]} color="#4BB864" mood={mood} inkThickness={0.045} />
            </group>
          ))}
          <group position={[0.68, 0, -2.1]} scale={0.86}>
            <CanadaMapleSign position={[0, 0, 0]} mood={mood} />
          </group>
        </group>
      )}

      {/* ================= BEAT 5C: RANDOM STRANGER AT THE GATE ================= */}
      {scene === "beat5c_gate" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -2]} material={airportFloorMat}>
            <planeGeometry args={[28, 28]} />
          </mesh>
          <InkedBox args={[14, 7.2, 0.4]} position={[0, 3.6, -4.6]} color="#E6ECF6" mood={mood} texture="plaster" inkThickness={0.04} />
          <InkedBox args={[2.1, 3.2, 0.2]} position={[0.0, 1.6, -4.35]} color="#3B4E7A" mood={mood} texture="brushed_metal" inkThickness={0.04} />
          <InkedSign text="GATE B12 • BOARDING" bg="#1E2B4D" fg="#FFD43B" border="#16121C" size={[2.75, 0.72]} position={[0.0, 3.95, -4.15]} />
          <SecondaryCharacterCard kind="stranger" position={[0.78, 1.05, -0.35]} size={[1.28, 2.02]} frame={frame} />
        </group>
      )}

      {/* ================= BEAT 6: AIRLINE BOARDROOM + CRASHING PROFIT GRAPH ================= */}
      {scene === "beat6_boardroom" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -2]} material={cabinCarpetMat}>
            <planeGeometry args={[24, 24]} />
          </mesh>
          <InkedBox args={[14, 7.6, 0.4]} position={[0, 3.8, -4.5]} color="#DCE2EE" mood={mood} texture="plaster" texRepeat={[4, 2]} inkThickness={0.04} />
          <InkedBox args={[4.6, 0.2, 1.7]} position={[0.35, 1.05, -2.1]} color="#8C5836" mood={mood} texture="wood" texRepeat={[3, 1]} inkThickness={0.04} />
          <InkedBox args={[0.3, 1.05, 1.2]} position={[-1.3, 0.52, -2.1]} color="#4A4E69" mood={mood} inkThickness={0.03} />
          <InkedBox args={[0.3, 1.05, 1.2]} position={[2.0, 0.52, -2.1]} color="#4A4E69" mood={mood} inkThickness={0.03} />

          {/* Sweating panicked executive behind table */}
          <SecondaryCharacterCard kind="exec" position={[0.85, 1.78, -2.55]} size={[1.38, 2.1]} frame={frame} />

          {/* Giant Boardroom Profit Chart Frame */}
          <InkedBox args={[3.8, 2.4, 0.16]} position={[-0.1, 3.65, -4.2]} color="#FFFFFF" mood={mood} inkThickness={0.05} />
          {/* Dramatic red jagged downward profit graph crashing through the floor */}
          <InkedBox args={[1.3, 0.22, 0.22]} position={[-1.05, 4.15, -3.95]} rotation={[0, 0, -0.22]} color="#E03131" mood={mood} emissive="#FF3B3B" emissiveIntensity={0.35} inkThickness={0.03} />
          <InkedBox args={[1.6, 0.24, 0.22]} position={[-0.05, 3.35, -3.95]} rotation={[0, 0, -0.72]} color="#E03131" mood={mood} emissive="#FF3B3B" emissiveIntensity={0.35} inkThickness={0.03} />
          <InkedBox args={[3.0, 0.26, 0.24]} position={[0.45, 1.55, -3.85]} rotation={[0, 0, -1.25]} color="#E03131" mood={mood} emissive="#FF3B3B" emissiveIntensity={0.4} inkThickness={0.035} />
          {/* Crashing -$1M / YEAR badge cleanly centered */}
          <InkedSign
            text="-$1M / YEAR"
            subtext="AIRLINE LOSS"
            bg="#E03131"
            fg="#FFFFFF"
            border="#16121C"
            size={[2.35, 0.92]}
            position={[0.0, 3.85, -3.7]}
            rotation={[0, 0, -0.05]}
          />
        </group>
      )}

      {/* ================= BEAT 7: NIGHT-BLUE CABIN + "BAG ROTHSTEIN" SUITCASE ================= */}
      {scene === "beat7_bag" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -1]} material={cabinCarpetMat}>
            <planeGeometry args={[14, 18]} />
          </mesh>
          <InkedBox args={[10, 6.4, 0.4]} position={[0, 3.2, -3.4]} color="#4B608E" mood={mood} texture="brushed_metal" texRepeat={[4, 2]} inkThickness={0.04} />
          {[-1.85, 0, 1.85].map((wx, i) => (
            <InkedCylinder key={i} args={[0.55, 0.55, 0.14, 16]} position={[wx, 3.0, -3.12]} rotation={[Math.PI * 0.5, 0, 0]} color="#172652" mood={mood} inkThickness={0.045} />
          ))}

          {/* Overhead warm reading spotlight lamp */}
          <InkedCylinder args={[0.22, 0.44, 0.3, 10]} position={[0.78, 4.25, -0.95]} color="#2B3452" mood={mood} inkThickness={0.03} />
          <InkedSphere radius={0.2} position={[0.78, 4.02, -0.95]} color="#FFE294" mood={mood} inkThickness={0.02} />

          {/* Seat 1A (Pip) & Seat 1B (Literal Suitcase wearing sunglasses!) tightly framed for 9:16 */}
          <FirstClassSeat position={[-0.82, 0, -1.15]} mood={mood} seatLabel="1A" />
          <FirstClassSeat position={[0.88, 0, -1.15]} mood={mood} seatLabel="1B" />

          {/* Literal cartoon inked suitcase wearing cool sunglasses in Seat 1B */}
          <group position={[0.88, 1.25, -0.86]} rotation={[0, -0.15, 0]}>
            <InkedBox args={[0.9, 1.1, 0.46]} position={[0, 0, 0]} color="#B8743B" mood={mood} texture="leather" inkThickness={0.045} />
            <InkedBox args={[0.36, 0.16, 0.12]} position={[0, 0.65, 0]} color="#2B2638" mood={mood} inkThickness={0.025} />
            <InkedBox args={[0.3, 0.18, 0.08]} position={[-0.2, 0.22, 0.25]} color="#16121C" mood={mood} inkThickness={0.015} />
            <InkedBox args={[0.3, 0.18, 0.08]} position={[0.2, 0.22, 0.25]} color="#16121C" mood={mood} inkThickness={0.015} />
            <InkedBox args={[0.16, 0.06, 0.06]} position={[0, 0.25, 0.25]} color="#16121C" mood={mood} inkThickness={0.01} />
            <InkedBox args={[0.11, 0.04, 0.02]} position={[-0.24, 0.26, 0.3]} rotation={[0, 0, 0.5]} color="#FFFFFF" mood={mood} inkThickness={0} showEdges={false} />
            <InkedBox args={[0.11, 0.04, 0.02]} position={[0.16, 0.26, 0.3]} rotation={[0, 0, 0.5]} color="#FFFFFF" mood={mood} inkThickness={0} showEdges={false} />
          </group>

          {/* Bold boarding pass tag reading "BAG ROTHSTEIN" cleanly framed inside 9:16 */}
          <InkedSign
            text="BAG ROTHSTEIN"
            subtext="SEAT 1B • FAKE NAME"
            bg="#FFF4CC"
            fg="#16121C"
            border="#E03131"
            size={[2.35, 0.9]}
            position={[0.05, 3.35, -0.8]}
            rotation={[0, 0, 0.03]}
          />
        </group>
      )}

      {/* ================= BEAT 8A: NIGHT-BLUE DETECTIVE CORKBOARD + RED YARN ================= */}
      {scene === "beat8_corkboard" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -2]} material={woodDeckMat}>
            <planeGeometry args={[20, 20]} />
          </mesh>
          <InkedBox args={[14, 7.6, 0.4]} position={[0, 3.8, -4.4]} color="#24325E" mood={mood} texture="plaster" inkThickness={0.04} />

          {/* Giant textured corkboard with wood frame */}
          <InkedBox args={[4.4, 3.1, 0.16]} position={[0.1, 3.05, -3.9]} color="#7D5234" mood={mood} texture="wood" inkThickness={0.05} />
          <InkedBox args={[4.05, 2.75, 0.18]} position={[0.1, 3.05, -3.86]} color="#D9A874" mood={mood} texture="corkboard" texRepeat={[3, 2]} inkThickness={0.03} />

          {/* Pinned yellow/white flight tickets across corkboard */}
          <InkedSign text="BAG ROTHSTEIN" bg="#FFD43B" fg="#16121C" border="#16121C" size={[1.3, 0.55]} position={[-0.85, 3.7, -3.66]} rotation={[0, 0, 0.07]} />
          <InkedSign text="10,000 FLIGHTS" bg="#FFFDF7" fg="#16121C" border="#16121C" size={[1.3, 0.55]} position={[1.05, 3.6, -3.66]} rotation={[0, 0, -0.06]} />
          <InkedSign text="FRAUD?" bg="#FFE3E3" fg="#D92626" border="#D92626" size={[1.2, 0.54]} position={[0.1, 2.45, -3.64]} rotation={[0, 0, 0.04]} />
          <InkedSign text="PARIS" bg="#FFFDF7" fg="#16121C" border="#16121C" size={[0.98, 0.44]} position={[-1.05, 2.35, -3.66]} rotation={[0, 0, -0.08]} />
          <InkedSign text="CANADA" bg="#FFFDF7" fg="#16121C" border="#16121C" size={[0.98, 0.44]} position={[1.25, 2.3, -3.66]} rotation={[0, 0, 0.08]} />

          {/* Crisscrossing bright red detective yarn connecting tickets */}
          <InkedBox args={[2.0, 0.05, 0.04]} position={[0.1, 3.65, -3.6]} rotation={[0, 0, -0.04]} color="#F03E3E" mood={mood} emissive="#FF4444" emissiveIntensity={0.45} inkThickness={0.01} showEdges={false} />
          <InkedBox args={[1.6, 0.05, 0.04]} position={[-0.35, 3.08, -3.6]} rotation={[0, 0, -0.7]} color="#F03E3E" mood={mood} emissive="#FF4444" emissiveIntensity={0.45} inkThickness={0.01} showEdges={false} />
          <InkedBox args={[1.7, 0.05, 0.04]} position={[0.6, 3.05, -3.6]} rotation={[0, 0, 0.68]} color="#F03E3E" mood={mood} emissive="#FF4444" emissiveIntensity={0.45} inkThickness={0.01} showEdges={false} />
        </group>
      )}

      {/* ================= BEAT 8B: CHICAGO GATE + GIANT "REVOKED" STAMP SLAM ================= */}
      {scene === "beat8_revoked" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -2]} material={airportFloorMat}>
            <planeGeometry args={[28, 28]} />
          </mesh>
          <InkedBox args={[14, 7.6, 0.4]} position={[0, 3.8, -4.6]} color="#2A3B6A" mood={mood} texture="plaster" inkThickness={0.04} />
          {/* Chicago Gate Header */}
          <InkedSign text="CHICAGO • GATE C4" subtext="PASS AUDIT" bg="#152148" fg="#FFD43B" border="#E03131" size={[2.75, 0.85]} position={[0, 4.35, -4.2]} />

          {/* Giant Golden Unlimited Ticket cleanly framed above Pip */}
          <InkedSign
            text="UNLIMITED PASS"
            subtext="STEVE ROTHSTEIN"
            bg="#FFD43B"
            fg="#16121C"
            border="#16121C"
            size={[2.35, 1.12]}
            position={[0.12, 2.85, -2.5]}
            rotation={[0, 0, -0.03]}
          />

          {/* Heavy Red "REVOKED" Rubber Stamp slamming onto the golden ticket! */}
          {showStamp && (
            <InkedSign
              text="REVOKED"
              bg="rgba(255,255,255,0.0)"
              fg="#E02424"
              border="#E02424"
              stampStyle
              size={[2.25, 0.96]}
              position={[0.12, 2.88, -2.18]}
              rotation={[0, 0, -0.14]}
              scale={stampScale}
            />
          )}
        </group>
      )}
    </group>
  );
};
