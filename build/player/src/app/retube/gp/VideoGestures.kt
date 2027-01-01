package app.retube.gp

import android.annotation.SuppressLint
import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.media.AudioManager
import android.os.Handler
import android.os.Looper
import android.text.InputType
import android.view.GestureDetector
import android.view.Gravity
import android.view.MotionEvent
import android.view.ScaleGestureDetector
import android.view.View
import android.view.ViewConfiguration
import android.view.WindowManager
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import android.widget.Toast
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/**
 * Gestures and player features over a video, shared by the Library player and full-screen videos in the browser.
 *
 *  - swipe up/down on the right: volume · on the left: brightness · left/right: seek (with a preview)
 *  - double-tap the left / right side: back / forward 10 s · the middle: play / pause
 *  - hold: 2x speed while held · pinch: zoom
 *  - menu: lock, sleep timer, playback speed, jump to time, A-B repeat, repeat, picture size (+ the host's own)
 *
 * Touches are handed to the player underneath (`under`) until they turn into one of these gestures, so the
 * player's own buttons and seek bar keep working.
 */
@SuppressLint("ViewConstructor")
class VideoGestures(private val act: Activity, private val ctl: Controls) : FrameLayout(act) {
    interface Controls {
        fun position(): Long
        fun duration(): Long
        fun seekTo(ms: Long)
        fun playing(): Boolean
        fun play(on: Boolean)
        fun speed(s: Float)
        fun loop(on: Boolean)
        /** Picture size: 0 fit, 1 fill (crop), 2 stretch; `zoom` on top of it (pinch). */
        fun picture(mode: Int, zoom: Float)
        /** Where controls live at the bottom (a touch starting there is left alone), in pixels. */
        fun bottomBar(): Int = 0
    }

    var under: View? = null
    var extraMenu: List<Pair<String, () -> Unit>> = emptyList()
    var onLockChanged: ((Boolean) -> Unit)? = null

    private val ui = Handler(Looper.getMainLooper())
    private val audio = act.getSystemService(Context.AUDIO_SERVICE) as AudioManager
    private val slop = ViewConfiguration.get(act).scaledTouchSlop * 2
    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()

    private val hud = LinearLayout(act).apply {
        orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER; visibility = GONE
        background = GradientDrawable().apply { cornerRadius = dp(18).toFloat(); setColor(Color.parseColor("#CC101012")) }
        setPadding(dp(20), dp(14), dp(20), dp(14))
    }
    private val hudText = TextView(act).apply { setTextColor(Color.WHITE); textSize = 17f; gravity = Gravity.CENTER; typeface = android.graphics.Typeface.DEFAULT_BOLD }
    private val hudBar = ProgressBar(act, null, android.R.attr.progressBarStyleHorizontal).apply {
        max = 100; progressTintList = android.content.res.ColorStateList.valueOf(Color.parseColor("#C8F542"))
        progressBackgroundTintList = android.content.res.ColorStateList.valueOf(Color.parseColor("#44FFFFFF"))
    }
    private val lockBtn = android.widget.ImageView(act).apply {
        setImageDrawable(Icon("lock")); contentDescription = "فتح القفل"; visibility = GONE
        background = GradientDrawable().apply { shape = GradientDrawable.OVAL; setColor(Color.parseColor("#AA101012")) }
        setPadding(dp(14), dp(14), dp(14), dp(14))
        setOnClickListener { setLocked(false) }
    }

    var locked = false; private set
    private var mode = 0              // 0 none, 1 seek, 2 volume, 3 brightness, 4 fast, 5 zoom
    private var downX = 0f; private var downY = 0f
    private var startPos = 0L; private var seekTarget = 0L
    private var startVol = 0; private var startBright = 0.5f
    private var forwarding = false
    private var zoom = 1f; private var pictureMode = 0
    private var speed = 1f
    private var abA = -1L; private var abB = -1L
    private var sleepAt = 0L

    init {
        hud.addView(hudText)
        hud.addView(hudBar, LinearLayout.LayoutParams(dp(160), dp(6)).apply { topMargin = dp(10) })
        addView(hud, LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT, Gravity.CENTER_HORIZONTAL or Gravity.TOP).apply { topMargin = dp(80) })
        addView(lockBtn, LayoutParams(dp(52), dp(52), Gravity.START or Gravity.CENTER_VERTICAL).apply { leftMargin = dp(24) })
        ui.postDelayed(object : Runnable {
            override fun run() {
                if (abA >= 0 && abB > abA && ctl.position() >= abB) ctl.seekTo(abA)               // A-B repeat
                if (sleepAt > 0 && System.currentTimeMillis() >= sleepAt) { sleepAt = 0; ctl.play(false); toast("مؤقت النوم: أُوقف التشغيل") }
                ui.postDelayed(this, 200)
            }
        }, 200)
    }

    // ---------------------------------------------------------------- gestures

    private val taps = GestureDetector(act, object : GestureDetector.SimpleOnGestureListener() {
        override fun onDoubleTap(e: MotionEvent): Boolean {
            if (locked) return false
            val third = width / 3f
            when {
                e.x < third -> { ctl.seekTo(max(0, ctl.position() - 10_000)); show("⟲  10 ث", -1) }
                e.x > width - third -> { ctl.seekTo(min(ctl.duration().takeIf { it > 0 } ?: Long.MAX_VALUE, ctl.position() + 10_000)); show("10 ث  ⟳", -1) }
                else -> { val p = !ctl.playing(); ctl.play(p); show(if (p) "▶  تشغيل" else "❚❚  إيقاف مؤقت", -1) }
            }
            stopForwarding()
            return true
        }

        override fun onLongPress(e: MotionEvent) {
            if (locked || mode != 0) return
            mode = 4
            stopForwarding()
            ctl.speed(2f)
            hud.visibility = VISIBLE; hudText.text = "2×  ▶▶"; hudBar.visibility = GONE
        }
    })

    private val pinch = ScaleGestureDetector(act, object : ScaleGestureDetector.SimpleOnScaleGestureListener() {
        override fun onScaleBegin(d: ScaleGestureDetector): Boolean { if (locked) return false; mode = 5; stopForwarding(); return true }
        override fun onScale(d: ScaleGestureDetector): Boolean {
            zoom = (zoom * d.scaleFactor).coerceIn(1f, 4f)
            ctl.picture(pictureMode, zoom)
            show("تكبير  ${(zoom * 100).toInt()}%", -1, keep = true)
            return true
        }
    })

    @SuppressLint("ClickableViewAccessibility")
    override fun onTouchEvent(e: MotionEvent): Boolean {
        if (locked) {
            if (e.actionMasked == MotionEvent.ACTION_UP) { lockBtn.visibility = VISIBLE; ui.removeCallbacks(hideLock); ui.postDelayed(hideLock, 2500) }
            return true
        }
        if (e.actionMasked == MotionEvent.ACTION_DOWN && ctl.bottomBar() > 0 && e.y > height - ctl.bottomBar()) {
            mode = -1                                       // the player's own bar: hands off
        }
        if (mode == -1) {
            forward(e)
            if (e.actionMasked == MotionEvent.ACTION_UP || e.actionMasked == MotionEvent.ACTION_CANCEL) mode = 0
            return true
        }
        pinch.onTouchEvent(e)
        taps.onTouchEvent(e)
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                downX = e.x; downY = e.y; mode = 0
                startPos = ctl.position(); seekTarget = startPos
                startVol = audio.getStreamVolume(AudioManager.STREAM_MUSIC)
                startBright = act.window.attributes.screenBrightness.takeIf { it >= 0 } ?: systemBrightness()
                forwarding = true
                forward(e)
            }
            MotionEvent.ACTION_MOVE -> {
                if (e.pointerCount > 1 || mode == 5 || mode == 4) return true
                val dx = e.x - downX; val dy = e.y - downY
                if (mode == 0 && (abs(dx) > slop || abs(dy) > slop)) {
                    mode = if (abs(dx) > abs(dy)) 1 else if (downX > width / 2f) 2 else 3
                    stopForwarding()
                }
                when (mode) {
                    1 -> {
                        val dur = ctl.duration()
                        val span = if (dur > 0) min(dur, 180_000L) else 120_000L       // a full swipe = up to 3 minutes
                        seekTarget = (startPos + (dx / width * span).toLong()).coerceIn(0, if (dur > 0) dur else Long.MAX_VALUE)
                        val diff = (seekTarget - startPos) / 1000
                        show("${if (diff >= 0) "+" else "−"}${clock(abs(diff) * 1000)}   ${clock(seekTarget)} / ${clock(dur)}", if (dur > 0) (seekTarget * 100 / dur).toInt() else -1, keep = true)
                    }
                    2 -> {
                        val maxV = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
                        val v = (startVol - dy / (height * 0.7f) * maxV).toInt().coerceIn(0, maxV)
                        audio.setStreamVolume(AudioManager.STREAM_MUSIC, v, 0)
                        show("🔊  الصوت ${v * 100 / maxV}%", v * 100 / maxV, keep = true)
                    }
                    3 -> {
                        val b = (startBright - dy / (height * 0.7f)).coerceIn(0.01f, 1f)
                        act.window.attributes = act.window.attributes.apply { screenBrightness = b }
                        show("☀  السطوع ${(b * 100).toInt()}%", (b * 100).toInt(), keep = true)
                    }
                }
                if (mode == 0) forward(e)
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                when (mode) {
                    1 -> ctl.seekTo(seekTarget)
                    4 -> ctl.speed(speed)
                }
                if (mode != 0) fade()
                if (forwarding) forward(e)
                forwarding = false
                if (e.actionMasked == MotionEvent.ACTION_UP || e.actionMasked == MotionEvent.ACTION_CANCEL) mode = 0
            }
            else -> if (forwarding) forward(e)
        }
        return true
    }

    private fun forward(e: MotionEvent) {
        val target = under ?: return
        val copy = MotionEvent.obtain(e)
        target.dispatchTouchEvent(copy)
        copy.recycle()
    }

    private fun stopForwarding() {
        if (!forwarding) return
        forwarding = false
        val target = under ?: return
        val cancel = MotionEvent.obtain(0, 0, MotionEvent.ACTION_CANCEL, 0f, 0f, 0)
        target.dispatchTouchEvent(cancel)
        cancel.recycle()
    }

    private fun systemBrightness(): Float = runCatching {
        android.provider.Settings.System.getInt(act.contentResolver, android.provider.Settings.System.SCREEN_BRIGHTNESS) / 255f
    }.getOrDefault(0.5f)

    // ---------------------------------------------------------------- the heads-up bubble

    private val hideHud = Runnable { hud.animate().alpha(0f).setDuration(200).withEndAction { hud.visibility = GONE; hud.alpha = 1f }.start() }
    private val hideLock = Runnable { if (locked) lockBtn.visibility = GONE }

    private fun show(text: String, level: Int, keep: Boolean = false) {
        ui.removeCallbacks(hideHud)
        hud.animate().cancel(); hud.alpha = 1f
        hud.visibility = VISIBLE
        hudText.text = text
        hudBar.visibility = if (level >= 0) VISIBLE else GONE
        if (level >= 0) hudBar.progress = level
        if (!keep) ui.postDelayed(hideHud, 700)
    }

    private fun fade() { ui.removeCallbacks(hideHud); ui.postDelayed(hideHud, 500) }

    private fun toast(t: String) = Toast.makeText(act, t, Toast.LENGTH_SHORT).show()

    // ---------------------------------------------------------------- the menu

    fun setLocked(on: Boolean) {
        locked = on
        lockBtn.visibility = if (on) VISIBLE else GONE
        if (on) { ui.removeCallbacks(hideLock); ui.postDelayed(hideLock, 2500); toast("الشاشة مقفلة — اضغط القفل لفتحها") }
        onLockChanged?.invoke(on)
    }

    fun showMenu() {
        val items = ArrayList<Pair<String, () -> Unit>>()
        items += "🔒  قفل الشاشة" to { setLocked(true) }
        items += "⏱  مؤقت النوم${if (sleepAt > 0) " · ${((sleepAt - System.currentTimeMillis()) / 60000) + 1} د متبقية" else ""}" to { sleepMenu() }
        items += "⏩  سرعة التشغيل · ${fmtSpeed(speed)}" to { speedMenu() }
        items += "⤵  الانتقال إلى وقت" to { jumpDialog() }
        items += "🔁  تكرار مقطع A-B${if (abA >= 0) " · ${clock(abA)}${if (abB > 0) " → ${clock(abB)}" else " → ?"}" else ""}" to { abMenu() }
        items += "🔂  تكرار الفيديو${if (looping) " · مفعّل" else ""}" to { looping = !looping; ctl.loop(looping); toast(if (looping) "التكرار مفعّل" else "التكرار متوقف") }
        items += "🖼  حجم الصورة · ${listOf("ملاءمة", "ملء", "تمديد")[pictureMode]}" to { sizeMenu() }
        items.addAll(extraMenu)
        list("المشغّل", items.map { it.first }) { items[it].second() }
    }

    private var looping = false

    private fun list(title: String, names: List<String>, pick: (Int) -> Unit) {
        AlertDialog.Builder(act, android.R.style.Theme_DeviceDefault_Dialog_Alert).setTitle(title)
            .setItems(names.toTypedArray()) { _, i -> pick(i) }.show()
    }

    private fun fmtSpeed(s: Float) = if (s == s.toInt().toFloat()) "${s.toInt()}×" else "${s}×"

    private fun speedMenu() {
        val speeds = listOf(0.25f, 0.5f, 0.75f, 1f, 1.25f, 1.5f, 1.75f, 2f, 2.5f, 3f)
        list("سرعة التشغيل", speeds.map { fmtSpeed(it) + if (it == speed) "  ✓" else "" }) { speed = speeds[it]; ctl.speed(speed); show("السرعة ${fmtSpeed(speed)}", -1) }
    }

    private fun sleepMenu() {
        val mins = listOf(0, 10, 15, 30, 45, 60, 90)
        list("مؤقت النوم", mins.map { if (it == 0) "إيقاف" else "$it دقيقة" }) {
            sleepAt = if (mins[it] == 0) 0 else System.currentTimeMillis() + mins[it] * 60_000L
            toast(if (mins[it] == 0) "مؤقت النوم متوقف" else "يتوقف التشغيل بعد ${mins[it]} دقيقة")
        }
    }

    private fun abMenu() {
        val names = listOf("ضع A هنا (${clock(ctl.position())})", "ضع B هنا (${clock(ctl.position())})", "إلغاء A-B")
        list("تكرار مقطع A-B", names) {
            when (it) {
                0 -> { abA = ctl.position(); if (abB in 0..abA) abB = -1; toast("وُضع A عند ${clock(abA)} — ضع B الآن") }
                1 -> { if (abA < 0 || ctl.position() <= abA) toast("ضع A أولاً، ثم B بعده في الفيديو") else { abB = ctl.position(); toast("تكرار ${clock(abA)} ← ${clock(abB)}") } }
                else -> { abA = -1; abB = -1; toast("تكرار A-B متوقف") }
            }
        }
    }

    private fun sizeMenu() {
        list("حجم الصورة", listOf("ملاءمة (الصورة كاملة)", "ملء الشاشة (قص)", "تمديد")) {
            pictureMode = it; zoom = 1f; ctl.picture(pictureMode, zoom)
        }
    }

    private fun jumpDialog() {
        val box = EditText(act).apply {
            hint = "مثلاً 1:25 أو 1:02:30"; inputType = InputType.TYPE_CLASS_DATETIME or InputType.TYPE_DATETIME_VARIATION_TIME
            setText(clock(ctl.position())); selectAll()
        }
        AlertDialog.Builder(act, android.R.style.Theme_DeviceDefault_Dialog_Alert).setTitle("الانتقال إلى وقت  (من ${clock(ctl.duration())})").setView(box)
            .setPositiveButton("انتقال") { _, _ ->
                val parts = box.text.toString().trim().split(":").mapNotNull { it.trim().toLongOrNull() }
                if (parts.isEmpty()) return@setPositiveButton
                val sec = parts.fold(0L) { acc, p -> acc * 60 + p }
                ctl.seekTo(sec * 1000)
            }.setNegativeButton("إلغاء", null).show()
    }

    companion object {
        fun clock(ms: Long): String {
            if (ms < 0) return "0:00"
            val s = ms / 1000
            return if (s >= 3600) "%d:%02d:%02d".format(s / 3600, s / 60 % 60, s % 60) else "%d:%02d".format(s / 60, s % 60)
        }

        /** Keeps the screen on and lets the window go dim/bright on its own (brightness gesture). */
        fun keepOn(act: Activity, on: Boolean) {
            if (on) act.window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
            else act.window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
    }
}
