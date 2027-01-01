package app.retube.gp

import android.graphics.Canvas
import android.graphics.ColorFilter
import android.graphics.Paint
import android.graphics.Path
import android.graphics.PixelFormat
import android.graphics.RectF
import android.graphics.Typeface
import android.graphics.drawable.Drawable

/** The player's icons, drawn in code on a 24×24 grid (no app resources: ReTube's APK is patched, not rebuilt).
 *  White line icons, the same look on every device (emoji differ from one phone to another). */
class Icon(kind: String, private val color: Int = 0xFFFFFFFF.toInt()) : Drawable() {
    var kind: String = kind
        set(v) { field = v; invalidateSelf() }

    private val line = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.STROKE; strokeCap = Paint.Cap.ROUND; strokeJoin = Paint.Join.ROUND }
    private val fill = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.FILL }
    private val txt = Paint(Paint.ANTI_ALIAS_FLAG).apply { textAlign = Paint.Align.CENTER; typeface = Typeface.DEFAULT_BOLD }

    override fun draw(c: Canvas) {
        val b = bounds; val s = minOf(b.width(), b.height()) / 24f
        c.save(); c.translate(b.exactCenterX() - 12 * s, b.exactCenterY() - 12 * s); c.scale(s, s)
        line.color = color; fill.color = color; txt.color = color; line.strokeWidth = 2f
        val p = Path()
        when (kind) {
            "play" -> { p.moveTo(7f, 4.5f); p.lineTo(20f, 12f); p.lineTo(7f, 19.5f); p.close(); c.drawPath(p, fill) }
            "pause" -> { c.drawRoundRect(RectF(6f, 4.5f, 10f, 19.5f), 1f, 1f, fill); c.drawRoundRect(RectF(14f, 4.5f, 18f, 19.5f), 1f, 1f, fill) }
            "back10", "fwd10" -> {
                val fwd = kind == "back10"   // drawn as the forward arrow; rewind is its mirror
                c.save(); if (fwd) c.scale(-1f, 1f, 12f, 12f)
                c.drawArc(RectF(3.5f, 4.5f, 20.5f, 21.5f), -80f, -290f, false, line)      // open circle, gap at the top right
                p.moveTo(8.2f, 1.6f); p.lineTo(12.6f, 4.6f); p.lineTo(8.6f, 7.8f); c.drawPath(p, line)   // arrow head
                c.restore()
                txt.textSize = 7.4f; c.drawText("10", 12f, 15.6f, txt)
            }
            "close" -> { c.drawLine(6f, 6f, 18f, 18f, line); c.drawLine(18f, 6f, 6f, 18f, line) }
            "episodes" -> {                                                                // stacked cards
                c.drawRoundRect(RectF(3f, 8f, 17f, 20f), 2f, 2f, line)
                p.moveTo(6.5f, 4.5f); p.lineTo(19f, 4.5f); p.quadTo(20.5f, 4.5f, 20.5f, 6f); p.lineTo(20.5f, 16.5f); c.drawPath(p, line)
                val t = Path(); t.moveTo(8.5f, 11f); t.lineTo(12.5f, 14f); t.lineTo(8.5f, 17f); t.close(); c.drawPath(t, fill)
            }
            "next" -> { p.moveTo(5f, 5f); p.lineTo(15.5f, 12f); p.lineTo(5f, 19f); p.close(); c.drawPath(p, fill); c.drawRoundRect(RectF(17f, 5f, 19.5f, 19f), 1f, 1f, fill) }
            "subs" -> {                                                                    // speech box with lines of text
                p.moveTo(4f, 4.5f); p.lineTo(20f, 4.5f); p.quadTo(22f, 4.5f, 22f, 6.5f); p.lineTo(22f, 15.5f); p.quadTo(22f, 17.5f, 20f, 17.5f)
                p.lineTo(10f, 17.5f); p.lineTo(6f, 21f); p.lineTo(6f, 17.5f); p.lineTo(4f, 17.5f); p.quadTo(2f, 17.5f, 2f, 15.5f); p.lineTo(2f, 6.5f); p.quadTo(2f, 4.5f, 4f, 4.5f); p.close()
                c.drawPath(p, line)
                c.drawLine(6f, 9.5f, 10f, 9.5f, line); c.drawLine(13f, 9.5f, 18f, 9.5f, line); c.drawLine(6f, 13f, 14f, 13f, line); c.drawLine(17f, 13f, 18f, 13f, line)
            }
            "speed" -> {                                                                   // gauge with a needle
                c.drawArc(RectF(3f, 5f, 21f, 23f), 160f, 220f, false, line)
                c.drawLine(12f, 14f, 16.5f, 9f, line); c.drawCircle(12f, 14f, 1.8f, fill)
            }
            "lock", "unlock" -> {
                c.drawRoundRect(RectF(5f, 11f, 19f, 21f), 2.5f, 2.5f, line)
                if (kind == "lock"){ p.moveTo(8f, 11f); p.lineTo(8f, 8f); p.cubicTo(8f, 2.7f, 16f, 2.7f, 16f, 8f); p.lineTo(16f, 11f) }
                else { p.moveTo(8f, 11f); p.lineTo(8f, 8f); p.cubicTo(8f, 3.2f, 15.2f, 2.9f, 15.9f, 7f) }
                c.drawPath(p, line); c.drawCircle(12f, 16f, 1.5f, fill)
            }
            "pip" -> { c.drawRoundRect(RectF(2f, 4f, 22f, 20f), 2.5f, 2.5f, line); c.drawRoundRect(RectF(12f, 11.5f, 19.5f, 17.5f), 1.5f, 1.5f, fill) }
            "more" -> { c.drawCircle(5f, 12f, 2f, fill); c.drawCircle(12f, 12f, 2f, fill); c.drawCircle(19f, 12f, 2f, fill) }
        }
        c.restore()
    }

    override fun setAlpha(a: Int) { line.alpha = a; fill.alpha = a; txt.alpha = a }
    override fun setColorFilter(f: ColorFilter?) { line.colorFilter = f; fill.colorFilter = f; txt.colorFilter = f }
    @Deprecated("Deprecated in Java") override fun getOpacity() = PixelFormat.TRANSLUCENT
}
