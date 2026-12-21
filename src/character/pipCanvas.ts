import type { PipExpression, PipGesture, PipProp } from "../types";

export interface PipDrawParams {
  expression: PipExpression;
  gesture: PipGesture;
  prop?: PipProp;
  seated?: boolean;
  /** 0 = eyes open, 0.5 = half-blink, 1 = fully shut */
  blink: number;
  /** 0 = closed, 0..1 = speech loudness / mouth openness */
  mouthOpen: number;
  /** Frame counter for subtle walk/wave motion (animated on ones) */
  frame: number;
  /** Body lean in degrees */
  leanDeg: number;
}

export const PIP_CANVAS_W = 680;
export const PIP_CANVAS_H = 1040;

const INK = "#16121C";
const SKIN = "#FFE3C8";
const SKIN_SHADE = "#ECD0C2";
const HAIR = "#2A2136";
const HAIR_HIGHLIGHT = "#463959";
const HOODIE = "#F4B928";
const HOODIE_SHADE = "#D99518";
const HOODIE_INNER = "#C27D14";
const GLASSES_FRAME = "#1C1826";
const GLASSES_LENS = "rgba(225, 246, 255, 0.34)";
const SNEAKER = "#364060";
const SOLE = "#F6F3EC";

/**
 * Draws Pip (100% original character, 3.5 heads tall) with crisp alpha transparency
 * (zero background haze/box), optional seated pose, and hand-held inked story props.
 */
export function drawPipToCanvas(ctx: CanvasRenderingContext2D, p: PipDrawParams): void {
  const W = PIP_CANVAS_W;
  const H = PIP_CANVAS_H;
  ctx.clearRect(0, 0, W, H);

  ctx.save();
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  const cx = W * 0.5;
  const groundY = H - 56;

  const isWalk = p.gesture === "walk" && !p.seated;
  const walkPhase = (p.frame / 10) * Math.PI;
  const bobY = isWalk
    ? -Math.abs(Math.sin(walkPhase)) * 26
    : p.gesture === "excited"
    ? -Math.abs(Math.sin(p.frame * 0.45)) * 16
    : Math.sin(p.frame * 0.12) * 3.5;

  const dynamicLean =
    p.leanDeg +
    (isWalk ? Math.sin(walkPhase) * 4.2 : 0) +
    (p.expression === "curious" ? -4 : 0) +
    (p.expression === "shocked" ? -2.5 : 0);

  const HH = 236;
  const headR = HH * 0.5;
  const legLen = p.seated ? HH * 0.72 : HH * 1.4;
  const torsoH = HH * 1.1;

  const hipY = groundY - legLen + bobY;
  const shoulderY = hipY - torsoH + 22;
  const headCenterY = shoulderY - headR + 14;

  const strokeMain = 13;
  const strokeDetail = 8.5;
  const limbWidth = 15.5;

  ctx.translate(cx, hipY);
  ctx.rotate((dynamicLean * Math.PI) / 180);
  ctx.translate(-cx, -hipY);

  // ---------------- 1. LEGS & GROUNDED SNEAKERS ----------------
  if (p.seated) {
    // Relaxed seated legs dangling comfortably in first-class seat
    ctx.strokeStyle = INK;
    ctx.lineWidth = limbWidth;
    ctx.beginPath();
    ctx.moveTo(cx - 38, hipY - 6);
    ctx.quadraticCurveTo(cx - 58, hipY + 75, cx - 44, groundY - 18);
    ctx.moveTo(cx + 38, hipY - 6);
    ctx.quadraticCurveTo(cx + 58, hipY + 75, cx + 44, groundY - 18);
    ctx.stroke();
    drawSneaker(ctx, cx - 50, groundY, -1);
    drawSneaker(ctx, cx + 50, groundY, 1);
  } else {
    const leftHipX = cx - 40;
    const rightHipX = cx + 40;
    const strideX = isWalk ? Math.sin(walkPhase) * 56 : 0;
    const liftL = isWalk ? Math.max(0, Math.cos(walkPhase)) * 24 : 0;
    const liftR = isWalk ? Math.max(0, -Math.cos(walkPhase)) * 24 : 0;

    const leftFootX = cx - 56 - strideX;
    const rightFootX = cx + 56 + strideX;
    const leftFootY = groundY - liftL;
    const rightFootY = groundY - liftR;

    ctx.strokeStyle = INK;
    ctx.lineWidth = limbWidth;

    ctx.beginPath();
    ctx.moveTo(leftHipX, hipY - 12);
    ctx.quadraticCurveTo(leftHipX - 14, (hipY + leftFootY) * 0.5, leftFootX, leftFootY - 22);
    ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(rightHipX, hipY - 12);
    ctx.quadraticCurveTo(rightHipX + 14, (hipY + rightFootY) * 0.5, rightFootX, rightFootY - 22);
    ctx.stroke();

    drawSneaker(ctx, leftFootX - 8, leftFootY, -1);
    drawSneaker(ctx, rightFootX + 8, rightFootY, 1);
  }

  // ---------------- 2. LEFT ARM ----------------
  drawArm(ctx, cx - 72, shoulderY + 38, "left", p.gesture, p.frame, limbWidth, "none");

  // ---------------- 3. MUSTARD-YELLOW HOODIE TORSO ----------------
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(cx - 72, shoulderY + 12);
  ctx.bezierCurveTo(cx - 96, shoulderY + 70, cx - 102, hipY - 40, cx - 84, hipY + 8);
  ctx.quadraticCurveTo(cx, hipY + 26, cx + 84, hipY + 8);
  ctx.bezierCurveTo(cx + 102, hipY - 40, cx + 96, shoulderY + 70, cx + 72, shoulderY + 12);
  ctx.quadraticCurveTo(cx, shoulderY - 10, cx - 72, shoulderY + 12);
  ctx.closePath();

  ctx.fillStyle = HOODIE;
  ctx.fill();

  ctx.save();
  ctx.clip();

  ctx.fillStyle = HOODIE_SHADE;
  ctx.beginPath();
  ctx.moveTo(cx - 115, shoulderY - 20);
  ctx.lineTo(cx - 32, shoulderY - 20);
  ctx.bezierCurveTo(cx - 46, shoulderY + 110, cx - 30, hipY - 30, cx + 95, hipY - 28);
  ctx.lineTo(cx + 110, hipY + 40);
  ctx.lineTo(cx - 115, hipY + 40);
  ctx.closePath();
  ctx.fill();

  ctx.fillStyle = HOODIE_INNER;
  ctx.fillRect(cx - 105, hipY - 14, 210, 40);
  ctx.strokeStyle = INK;
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.moveTo(cx - 95, hipY - 14);
  ctx.quadraticCurveTo(cx, hipY - 2, cx + 95, hipY - 14);
  ctx.stroke();

  ctx.fillStyle = HOODIE_SHADE;
  ctx.beginPath();
  ctx.moveTo(cx - 44, hipY - 96);
  ctx.lineTo(cx + 44, hipY - 96);
  ctx.lineTo(cx + 62, hipY - 26);
  ctx.quadraticCurveTo(cx, hipY - 14, cx - 62, hipY - 26);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = INK;
  ctx.lineWidth = 6.5;
  ctx.stroke();

  ctx.restore();

  ctx.strokeStyle = INK;
  ctx.lineWidth = strokeMain;
  ctx.stroke();

  ctx.fillStyle = HOODIE;
  ctx.beginPath();
  ctx.ellipse(cx, shoulderY + 12, 68, 28, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = INK;
  ctx.lineWidth = 10;
  ctx.stroke();

  // Hoodie drawstrings
  ctx.strokeStyle = SOLE;
  ctx.lineWidth = 8.5;
  ctx.beginPath();
  ctx.moveTo(cx - 18, shoulderY + 26);
  ctx.quadraticCurveTo(cx - 24, shoulderY + 72, cx - 20, shoulderY + 106);
  ctx.moveTo(cx + 18, shoulderY + 26);
  ctx.quadraticCurveTo(cx + 22, shoulderY + 68, cx + 18, shoulderY + 98);
  ctx.stroke();

  ctx.strokeStyle = INK;
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  ctx.moveTo(cx - 18, shoulderY + 26);
  ctx.quadraticCurveTo(cx - 24, shoulderY + 72, cx - 20, shoulderY + 106);
  ctx.moveTo(cx + 18, shoulderY + 26);
  ctx.quadraticCurveTo(cx + 22, shoulderY + 68, cx + 18, shoulderY + 98);
  ctx.stroke();
  ctx.restore();

  // ---------------- 4. RIGHT ARM + HAND-HELD PROP ----------------
  drawArm(ctx, cx + 72, shoulderY + 38, "right", p.gesture, p.frame, limbWidth, p.prop ?? "none");

  // ---------------- 5. ROUND EXPRESSIVE HEAD ----------------
  const headTilt =
    p.expression === "curious"
      ? -7
      : p.expression === "confused"
      ? 9
      : p.expression === "smug"
      ? -4
      : 0;

  ctx.save();
  ctx.translate(cx, headCenterY);
  ctx.rotate((headTilt * Math.PI) / 180);

  for (const dir of [-1, 1]) {
    ctx.fillStyle = dir === -1 ? SKIN_SHADE : SKIN;
    ctx.beginPath();
    ctx.ellipse(dir * (headR - 2), 6, 18, 24, dir * 0.15, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = INK;
    ctx.lineWidth = 10;
    ctx.stroke();
  }

  ctx.beginPath();
  ctx.ellipse(0, 0, headR * 1.03, headR * 0.96, 0, 0, Math.PI * 2);
  ctx.fillStyle = SKIN;
  ctx.fill();

  ctx.save();
  ctx.clip();
  ctx.fillStyle = SKIN_SHADE;
  ctx.beginPath();
  ctx.arc(38, -26, headR * 1.15, 0, Math.PI * 2);
  ctx.rect(-headR * 1.4, -headR * 1.4, headR * 2.8, headR * 2.8);
  ctx.fill("evenodd");
  ctx.restore();

  ctx.beginPath();
  ctx.ellipse(0, 2, headR * 1.03, headR * 0.96, 0, 0.25 * Math.PI, 0.95 * Math.PI);
  ctx.strokeStyle = INK;
  ctx.lineWidth = strokeMain + 4;
  ctx.stroke();

  ctx.beginPath();
  ctx.ellipse(0, 0, headR * 1.03, headR * 0.96, 0, 0, Math.PI * 2);
  ctx.strokeStyle = INK;
  ctx.lineWidth = strokeMain;
  ctx.stroke();

  // Espresso hair swoop
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(-headR * 0.88, -headR * 0.34);
  ctx.bezierCurveTo(-headR * 0.95, -headR * 1.12, -headR * 0.12, -headR * 1.28, headR * 0.38, -headR * 1.06);
  ctx.bezierCurveTo(headR * 0.72, -headR * 1.26, headR * 0.95, -headR * 0.86, headR * 0.86, -headR * 0.42);
  ctx.bezierCurveTo(headR * 0.48, -headR * 0.78, headR * 0.02, -headR * 0.62, -headR * 0.36, -headR * 0.78);
  ctx.bezierCurveTo(-headR * 0.64, -headR * 0.64, -headR * 0.76, -headR * 0.42, -headR * 0.88, -headR * 0.34);
  ctx.closePath();
  ctx.fillStyle = HAIR;
  ctx.fill();

  ctx.strokeStyle = HAIR_HIGHLIGHT;
  ctx.lineWidth = 7;
  ctx.beginPath();
  ctx.moveTo(-26, -headR * 0.98);
  ctx.quadraticCurveTo(18, -headR * 1.08, 52, -headR * 0.9);
  ctx.stroke();

  ctx.strokeStyle = INK;
  ctx.lineWidth = 10.5;
  ctx.stroke();
  ctx.restore();

  // ---------------- 6. EYES, BROWS & OVERSIZED ROUND GLASSES ----------------
  const eyeY = -6;
  const eyeSep = 48;
  const glassR = 44;
  const glassPopY = p.expression === "shocked" ? -6 : 0;

  drawEyes(ctx, eyeSep, eyeY, p.expression, p.blink);

  ctx.save();
  ctx.translate(0, glassPopY);
  for (const dir of [-1, 1]) {
    const gx = dir * eyeSep;
    ctx.fillStyle = GLASSES_LENS;
    ctx.beginPath();
    ctx.arc(gx, eyeY, glassR, 0, Math.PI * 2);
    ctx.fill();

    ctx.save();
    ctx.clip();
    ctx.strokeStyle = "rgba(255, 255, 255, 0.58)";
    ctx.lineWidth = 9;
    ctx.beginPath();
    ctx.moveTo(gx - 24, eyeY - 30);
    ctx.lineTo(gx - 4, eyeY - 12);
    ctx.stroke();
    ctx.restore();

    ctx.strokeStyle = GLASSES_FRAME;
    ctx.lineWidth = 10.5;
    ctx.beginPath();
    ctx.arc(gx, eyeY, glassR, 0, Math.PI * 2);
    ctx.stroke();
  }

  ctx.strokeStyle = GLASSES_FRAME;
  ctx.lineWidth = 9;
  ctx.beginPath();
  ctx.moveTo(-eyeSep + glassR - 2, eyeY - 2);
  ctx.quadraticCurveTo(0, eyeY - 12, eyeSep - glassR + 2, eyeY - 2);
  ctx.moveTo(-eyeSep - glassR + 2, eyeY - 4);
  ctx.lineTo(-headR + 2, eyeY - 6);
  ctx.moveTo(eyeSep + glassR - 2, eyeY - 4);
  ctx.lineTo(headR - 2, eyeY - 6);
  ctx.stroke();
  ctx.restore();

  drawBrows(ctx, eyeSep, eyeY - glassR - 12, p.expression, strokeDetail);

  if (p.expression === "panicked") {
    ctx.fillStyle = "#8BD8FF";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.moveTo(headR - 18, -42);
    ctx.bezierCurveTo(headR - 4, -18, headR - 4, -4, headR - 18, -4);
    ctx.bezierCurveTo(headR - 32, -4, headR - 32, -18, headR - 18, -42);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  }

  drawMouth(ctx, 0, 56, p.expression, p.mouthOpen, strokeDetail);

  ctx.restore();
  ctx.restore();
}

function drawHeldProp(ctx: CanvasRenderingContext2D, hx: number, hy: number, prop: PipProp, frame: number): void {
  if (prop === "none") return;
  ctx.save();
  ctx.translate(hx, hy);

  if (prop === "golden_ticket" || prop === "companion_pass") {
    const tilt = -0.22 + Math.sin(frame * 0.25) * 0.05;
    ctx.rotate(tilt);
    // Crisp gleaming golden boarding ticket
    ctx.fillStyle = "#FFD43B";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 8;
    ctx.beginPath();
    ctx.roundRect(-24, -108, 152, 92, 12);
    ctx.fill();
    ctx.stroke();

    // Inner bright shimmer stripe
    ctx.fillStyle = "#FFF3A8";
    ctx.fillRect(-10, -98, 42, 72);
    // Ticket stub dashed line
    ctx.strokeStyle = "#A36A00";
    ctx.lineWidth = 4;
    ctx.setLineDash([7, 7]);
    ctx.beginPath();
    ctx.moveTo(82, -102);
    ctx.lineTo(82, -22);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = INK;
    ctx.font = "900 22px 'Arial Black', sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(prop === "companion_pass" ? "+1 FREE" : "1ST CLASS", 48, -62);
    ctx.font = "900 18px 'Arial Black', sans-serif";
    ctx.fillText("UNLIMITED", 48, -36);
  } else if (prop === "cash_stack") {
    ctx.rotate(-0.18);
    // Thick green cash wad
    for (let k = 2; k >= 0; k--) {
      ctx.fillStyle = k === 0 ? "#58C468" : "#3F9E4E";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.roundRect(-20 + k * 6, -78 - k * 8, 124, 68, 8);
      ctx.fill();
      ctx.stroke();
    }
    ctx.fillStyle = "#FFE57F";
    ctx.fillRect(28, -78, 28, 68);
    ctx.strokeStyle = INK;
    ctx.lineWidth = 5;
    ctx.strokeRect(28, -78, 28, 68);
    ctx.fillStyle = INK;
    ctx.font = "900 30px 'Arial Black', sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("$", 42, -33);
  } else if (prop === "croissant") {
    ctx.rotate(-0.2);
    ctx.fillStyle = "#F0A842";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 8;
    ctx.beginPath();
    ctx.ellipse(24, -34, 64, 34, -0.15, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.strokeStyle = "#B86E18";
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.arc(4, -34, 24, -1.1, 1.1);
    ctx.arc(38, -34, 24, -1.1, 1.1);
    ctx.stroke();
  } else if (prop === "sandwich") {
    ctx.rotate(-0.1);
    // Giant cartoon stacked sandwich
    const layers: Array<[number, number, string]> = [
      [-16, 22, "#E8B064"], // bottom bread
      [-32, 16, "#56C460"], // lettuce
      [-46, 14, "#E84A4A"], // tomato
      [-58, 12, "#FFD23F"], // cheese
      [-74, 16, "#D97559"], // deli meat
      [-94, 22, "#E8B064"], // top bread
    ];
    for (const [ly, lh, col] of layers) {
      ctx.fillStyle = col;
      ctx.strokeStyle = INK;
      ctx.lineWidth = 6.5;
      ctx.beginPath();
      ctx.roundRect(-24, ly, 124, lh, 10);
      ctx.fill();
      ctx.stroke();
    }
  }
  ctx.restore();
}

function drawSneaker(ctx: CanvasRenderingContext2D, x: number, groundY: number, dir: 1 | -1): void {
  ctx.save();
  ctx.translate(x, groundY);
  ctx.scale(dir, 1);
  ctx.beginPath();
  ctx.moveTo(-22, -26);
  ctx.lineTo(14, -26);
  ctx.quadraticCurveTo(42, -24, 44, -6);
  ctx.lineTo(-24, -6);
  ctx.closePath();
  ctx.fillStyle = SNEAKER;
  ctx.fill();
  ctx.strokeStyle = INK;
  ctx.lineWidth = 9;
  ctx.stroke();
  ctx.fillStyle = SOLE;
  ctx.fillRect(-24, -10, 68, 10);
  ctx.strokeStyle = INK;
  ctx.lineWidth = 7;
  ctx.strokeRect(-24, -10, 68, 10);
  ctx.restore();
}

function drawArm(
  ctx: CanvasRenderingContext2D,
  sx: number,
  sy: number,
  side: "left" | "right",
  gesture: PipGesture,
  frame: number,
  limbWidth: number,
  prop: PipProp
): void {
  const dir = side === "left" ? -1 : 1;
  let ex = sx + dir * 48;
  let ey = sy + 96;
  let hx = sx + dir * 56;
  let hy = sy + 188;

  if (prop !== "none" && side === "right") {
    // Hold prop up clearly where camera & viewer see it instantly
    ex = sx + 82;
    ey = sy + 16;
    hx = sx + 128;
    hy = sy - 46 + Math.sin(frame * 0.25) * 6;
  } else if (gesture === "walk") {
    const swing = Math.sin((frame / 10) * Math.PI) * 52 * dir;
    ex = sx + dir * 32 + swing * 0.5;
    ey = sy + 88;
    hx = sx + dir * 24 + swing;
    hy = sy + 172;
  } else if (gesture === "point" && side === "right") {
    ex = sx + 74;
    ey = sy - 10;
    hx = sx + 148;
    hy = sy - 44;
  } else if (gesture === "wave" && side === "right") {
    const w = Math.sin(frame * 0.65) * 28;
    ex = sx + 82;
    ey = sy - 30;
    hx = sx + 108 + w;
    hy = sy - 118;
  } else if (gesture === "shrug") {
    ex = sx + dir * 74;
    ey = sy + 36;
    hx = sx + dir * 114;
    hy = sy - 12;
  } else if (gesture === "excited") {
    const bounce = Math.sin(frame * 0.5) * 14;
    ex = sx + dir * 78;
    ey = sy - 38 + bounce;
    hx = sx + dir * 116;
    hy = sy - 118 + bounce;
  }

  ctx.strokeStyle = INK;
  ctx.lineWidth = limbWidth;
  ctx.beginPath();
  ctx.moveTo(sx, sy);
  ctx.quadraticCurveTo(ex, ey, hx, hy);
  ctx.stroke();

  if (prop !== "none" && side === "right") {
    drawHeldProp(ctx, hx, hy, prop, frame);
  }

  ctx.fillStyle = INK;
  ctx.beginPath();
  ctx.arc(hx, hy, 14, 0, Math.PI * 2);
  ctx.fill();
}

function drawEyes(
  ctx: CanvasRenderingContext2D,
  eyeSep: number,
  eyeY: number,
  expression: PipExpression,
  blink: number
): void {
  const lookOffsetX = expression === "confused" ? 9 : expression === "smug" ? 5 : 0;

  for (const dir of [-1, 1]) {
    const ex = dir * eyeSep;

    if (expression === "laughing") {
      ctx.strokeStyle = INK;
      ctx.lineWidth = 9.5;
      ctx.beginPath();
      ctx.arc(ex, eyeY + 8, 17, Math.PI * 1.15, Math.PI * 1.85);
      ctx.stroke();
      continue;
    }

    if (blink >= 0.85) {
      ctx.strokeStyle = INK;
      ctx.lineWidth = 8.5;
      ctx.beginPath();
      ctx.moveTo(ex - 16, eyeY + 2);
      ctx.quadraticCurveTo(ex, eyeY + 8, ex + 16, eyeY + 2);
      ctx.stroke();
      continue;
    }

    const openScale = 1 - blink * 0.65;

    if (expression === "shocked" || expression === "panicked") {
      ctx.fillStyle = "#FFFFFF";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 6;
      ctx.beginPath();
      ctx.ellipse(ex, eyeY, 18, 22 * openScale, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = INK;
      ctx.beginPath();
      ctx.arc(ex + (expression === "panicked" ? dir * 2 : 0), eyeY, 6.5, 0, Math.PI * 2);
      ctx.fill();
      continue;
    }

    const rx = 10.5;
    const ry = 13.5 * openScale;
    ctx.fillStyle = INK;
    ctx.beginPath();
    ctx.ellipse(ex + lookOffsetX, eyeY + 2, rx, Math.max(3, ry), 0, 0, Math.PI * 2);
    ctx.fill();

    if (expression === "deadpan" || expression === "smug") {
      const lidY = expression === "deadpan" ? eyeY - 2 : eyeY - 5;
      ctx.fillStyle = SKIN;
      ctx.fillRect(ex - 22, eyeY - 22, 44, lidY - (eyeY - 22));
      ctx.strokeStyle = INK;
      ctx.lineWidth = 7.5;
      ctx.beginPath();
      ctx.moveTo(ex - 18, lidY);
      ctx.lineTo(ex + 18, expression === "smug" ? lidY + dir * 4 : lidY);
      ctx.stroke();
    }
  }
}

function drawBrows(
  ctx: CanvasRenderingContext2D,
  eyeSep: number,
  browY: number,
  expression: PipExpression,
  strokeWidth: number
): void {
  ctx.strokeStyle = INK;
  ctx.lineWidth = strokeWidth;

  for (const dir of [-1, 1]) {
    const bx = dir * eyeSep;
    ctx.beginPath();
    switch (expression) {
      case "curious":
        if (dir === 1) {
          ctx.moveTo(bx - 16, browY - 4);
          ctx.quadraticCurveTo(bx, browY - 18, bx + 18, browY - 6);
        } else {
          ctx.moveTo(bx - 16, browY + 2);
          ctx.lineTo(bx + 16, browY + 2);
        }
        break;
      case "smug":
        ctx.moveTo(bx - 16, browY + (dir === 1 ? -6 : 4));
        ctx.lineTo(bx + 16, browY + (dir === 1 ? 4 : -4));
        break;
      case "shocked":
        ctx.moveTo(bx - 18, browY - 8);
        ctx.quadraticCurveTo(bx, browY - 26, bx + 18, browY - 8);
        break;
      case "panicked":
        ctx.moveTo(bx - 16, browY + (dir === -1 ? 4 : -10));
        ctx.lineTo(bx + 16, browY + (dir === -1 ? -10 : 4));
        break;
      case "laughing":
        ctx.moveTo(bx - 16, browY - 4);
        ctx.quadraticCurveTo(bx, browY - 14, bx + 16, browY - 4);
        break;
      case "confused":
        ctx.moveTo(bx - 16, browY + (dir === -1 ? 6 : -10));
        ctx.quadraticCurveTo(bx, browY - 4, bx + 16, browY + (dir === -1 ? -6 : 2));
        break;
      case "deadpan":
        ctx.moveTo(bx - 18, browY + 6);
        ctx.lineTo(bx + 18, browY + 6);
        break;
      case "neutral":
      default:
        ctx.moveTo(bx - 16, browY);
        ctx.quadraticCurveTo(bx, browY - 7, bx + 16, browY);
        break;
    }
    ctx.stroke();
  }
}

function drawMouth(
  ctx: CanvasRenderingContext2D,
  mx: number,
  my: number,
  expression: PipExpression,
  mouthOpen: number,
  strokeWidth: number
): void {
  const open = Math.max(0, Math.min(1, mouthOpen));
  ctx.strokeStyle = INK;
  ctx.lineWidth = strokeWidth;

  if (open > 0.14) {
    const w = 16 + open * 24;
    const h = 10 + open * 24;
    ctx.fillStyle = "#542230";

    ctx.beginPath();
    if (expression === "shocked" || expression === "panicked") {
      ctx.ellipse(mx, my + 4, w * 0.72, h * 0.92, 0, 0, Math.PI * 2);
    } else {
      ctx.moveTo(mx - w, my - 4);
      ctx.quadraticCurveTo(mx, my - 8, mx + w, my - 4);
      ctx.bezierCurveTo(mx + w * 0.9, my + h * 1.2, mx - w * 0.9, my + h * 1.2, mx - w, my - 4);
    }
    ctx.closePath();
    ctx.fill();

    if (open > 0.45) {
      ctx.save();
      ctx.clip();
      ctx.fillStyle = "#E87A88";
      ctx.beginPath();
      ctx.ellipse(mx, my + h * 0.85, w * 0.65, h * 0.48, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    ctx.stroke();
    return;
  }

  ctx.beginPath();
  switch (expression) {
    case "laughing":
      ctx.fillStyle = "#542230";
      ctx.moveTo(mx - 32, my - 4);
      ctx.quadraticCurveTo(mx, my - 2, mx + 32, my - 4);
      ctx.bezierCurveTo(mx + 26, my + 30, mx - 26, my + 30, mx - 32, my - 4);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      break;
    case "smug":
      ctx.moveTo(mx - 20, my + 4);
      ctx.quadraticCurveTo(mx + 6, my + 8, mx + 26, my - 8);
      ctx.stroke();
      break;
    case "shocked":
      ctx.fillStyle = "#542230";
      ctx.ellipse(mx, my + 4, 15, 19, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      break;
    case "panicked":
      ctx.moveTo(mx - 24, my + 6);
      ctx.bezierCurveTo(mx - 12, my - 6, mx + 12, my + 16, mx + 24, my + 2);
      ctx.stroke();
      break;
    case "confused":
      ctx.moveTo(mx - 20, my + 6);
      ctx.bezierCurveTo(mx - 6, my - 2, mx + 6, my + 10, mx + 20, my);
      ctx.stroke();
      break;
    case "deadpan":
      ctx.moveTo(mx - 22, my + 4);
      ctx.lineTo(mx + 22, my + 4);
      ctx.stroke();
      break;
    case "curious":
      ctx.moveTo(mx - 12, my + 2);
      ctx.quadraticCurveTo(mx + 2, my + 8, mx + 16, my);
      ctx.stroke();
      break;
    case "neutral":
    default:
      ctx.moveTo(mx - 20, my);
      ctx.quadraticCurveTo(mx, my + 14, mx + 20, my);
      ctx.stroke();
      break;
  }
}
