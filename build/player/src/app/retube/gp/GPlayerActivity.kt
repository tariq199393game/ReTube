package app.retube.gp

import android.app.Activity
import android.app.PictureInPictureParams
import android.content.Intent
import android.content.pm.ActivityInfo
import android.content.res.ColorStateList
import android.content.res.Configuration
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.StateListDrawable
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.util.Rational
import android.view.Gravity
import android.view.KeyEvent
import android.view.SurfaceView
import android.view.View
import android.view.ViewGroup
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.view.WindowManager
import android.widget.FrameLayout
import android.widget.HorizontalScrollView
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.ScrollView
import android.widget.SeekBar
import android.widget.TextView
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.MediaMetadata
import androidx.media3.common.MimeTypes
import androidx.media3.common.PlaybackException
import androidx.media3.common.PlaybackParameters
import androidx.media3.common.Player
import androidx.media3.common.TrackSelectionOverride
import androidx.media3.common.Tracks
import androidx.media3.common.VideoSize
import androidx.media3.datasource.DefaultDataSource
import androidx.media3.datasource.DefaultHttpDataSource
import androidx.media3.exoplayer.DefaultRenderersFactory
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory
import org.json.JSONArray
import org.json.JSONObject
import kotlin.math.max
import kotlin.math.min

/**
 * ReTube's player, from Grabit's: ExoPlayer (hardware decoding, frame pacing, software fallback) with Grabit's gestures,
 * in a Netflix-style frame: episodes, next episode, audio & subtitles, speed, lock, picture-in-picture.
 * Opened like the VLC player (extras url / title / sub / start; result pos / dur / ended); a season comes in `queue`,
 * the full result goes out in `result`. A file ExoPlayer cannot play comes back with "fallback" so VLC takes over.
 */
@androidx.annotation.OptIn(androidx.media3.common.util.UnstableApi::class)
class GPlayerActivity : Activity() {
    companion object {
        @JvmField var use: Boolean = false          // set from the page: open this player instead of VLC
        @JvmField var queue: String? = null          // {"items":[{url,title,sub,start}], "index":n, "series":"..."}
        @JvmField var result: String? = null         // {"index","pos","dur","ended","watched":[..],"fallback"}
        private const val UA = "Mozilla/5.0 (Linux; Android) QanawatTV"
        private const val RED = "#E50914"
    }

    data class Ep(val url: String, val title: String, val sub: String?, val start: Long)

    private lateinit var player: ExoPlayer
    private lateinit var gestures: VideoGestures
    private lateinit var surface: SurfaceView
    private lateinit var stage: FrameLayout
    private lateinit var ctrl: FrameLayout
    private lateinit var titleView: TextView
    private lateinit var subView: TextView
    private lateinit var playBtn: ImageView
    private val playIcon = Icon("pause")
    private lateinit var hint: TextView
    private lateinit var seek: SeekBar
    private lateinit var posText: TextView
    private lateinit var durText: TextView
    private lateinit var liveTag: TextView
    private lateinit var spinner: ProgressBar
    private lateinit var nextBtn: View
    private lateinit var epsBtn: View
    private lateinit var seekRow: LinearLayout
    private var panel: View? = null
    private var nextCard: View? = null
    private var nextDismissed = -1

    private var eps: List<Ep> = emptyList()
    private var series = ""
    private val watched = sortedSetOf<Int>()
    private var fallback = false
    private var pictureMode = 0
    private var zoom = 1f
    private var speed = 1f
    private var dragging = false
    private val ui = Handler(Looper.getMainLooper())
    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()
    private val isTv by lazy { (getSystemService(UI_MODE_SERVICE) as android.app.UiModeManager).currentModeType == Configuration.UI_MODE_TYPE_TELEVISION }

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        try { create() } catch (t: Throwable) {
            android.util.Log.e("GPlayer", "could not start", t)
            fallback = true; done = true
            result = JSONObject().put("index", 0).put("pos", 0).put("dur", 0).put("ended", false).put("fallback", true).put("watched", JSONArray()).toString()
            setResult(RESULT_OK, Intent()); finish()
        }
    }

    private fun create() {
        readQueue()
        if (eps.isEmpty()) { finish(); return }
        val start = intent.getIntExtra("gpIndex", startIndex).coerceIn(0, eps.size - 1)

        val http = DefaultHttpDataSource.Factory().setUserAgent(UA).setAllowCrossProtocolRedirects(true)
            .setConnectTimeoutMs(15_000).setReadTimeoutMs(20_000)
        val renderers = DefaultRenderersFactory(this).setEnableDecoderFallback(true)
            .setExtensionRendererMode(DefaultRenderersFactory.EXTENSION_RENDERER_MODE_ON)
        player = ExoPlayer.Builder(this, renderers)
            .setMediaSourceFactory(DefaultMediaSourceFactory(DefaultDataSource.Factory(this, http)))
            .setSeekBackIncrementMs(10_000).setSeekForwardIncrementMs(10_000).build()
        player.setVideoChangeFrameRateStrategy(C.VIDEO_CHANGE_FRAME_RATE_STRATEGY_ONLY_IF_SEAMLESS)
        preferredAudio()?.let { langs -> player.trackSelectionParameters = player.trackSelectionParameters.buildUpon().setPreferredAudioLanguages(*langs).build() }
        player.setMediaItems(eps.map { item(it) }, start, eps[start].start)
        player.prepare(); player.playWhenReady = true

        buildUi()
        player.setVideoSurfaceView(surface)
        player.addListener(object : Player.Listener {
            override fun onVideoSizeChanged(v: VideoSize) = layoutVideo()
            override fun onIsPlayingChanged(p: Boolean) { playIcon.kind = if (p) "pause" else "play"; if (p) hideSoon() else showCtrl(false) }
            override fun onPlaybackStateChanged(s: Int) {
                spinner.visibility = if (s == Player.STATE_BUFFERING) View.VISIBLE else View.GONE
                if (s == Player.STATE_ENDED){ watched.add(player.currentMediaItemIndex); finishWithResult(true) }
            }
            override fun onMediaItemTransition(item: MediaItem?, reason: Int) {
                if (reason == Player.MEDIA_ITEM_TRANSITION_REASON_AUTO) watched.add(player.currentMediaItemIndex - 1)
                hideNext(); refreshTitles()
            }
            override fun onMediaMetadataChanged(m: MediaMetadata) = refreshTitles()
            override fun onPlayerError(error: PlaybackException) { fallback = true; finishWithResult(false) }   // VLC takes over
        })
        refreshTitles()
        ui.post(tick)
        showCtrl(true)
        requestedOrientation = if (isTv) ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED else ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
    }

    private var startIndex = 0
    private fun readQueue() {
        val url = intent.getStringExtra("url") ?: ""
        val title = intent.getStringExtra("title") ?: ""
        val q = queue; queue = null; result = null
        if (q != null) runCatching {
            val o = JSONObject(q); val arr = o.getJSONArray("items")
            val list = (0 until arr.length()).map { arr.getJSONObject(it) }
                .map { Ep(it.optString("url"), it.optString("title"), it.optString("sub").ifBlank { null }, it.optLong("start", 0)) }
            val i = o.optInt("index", 0)
            if (list.isNotEmpty() && list.getOrNull(i)?.url == url){ eps = list; startIndex = i; series = o.optString("series") }
        }
        if (eps.isEmpty() && url.isNotBlank())
            eps = listOf(Ep(url, title, intent.getStringExtra("sub")?.ifBlank { null }, intent.getLongExtra("start", 0)))
    }

    private fun item(e: Ep): MediaItem {
        val b = MediaItem.Builder().setUri(Uri.parse(e.url)).setMediaMetadata(MediaMetadata.Builder().setTitle(e.title).build())
        if (e.url.contains(".m3u8", true)) b.setMimeType(MimeTypes.APPLICATION_M3U8)
        e.sub?.let { s ->
            val mime = when { s.contains(".vtt", true) -> MimeTypes.TEXT_VTT; s.contains(".ass", true) || s.contains(".ssa", true) -> MimeTypes.TEXT_SSA; else -> MimeTypes.APPLICATION_SUBRIP }
            b.setSubtitleConfigurations(listOf(MediaItem.SubtitleConfiguration.Builder(Uri.parse(s)).setMimeType(mime).setLabel("الترجمة").setSelectionFlags(C.SELECTION_FLAG_DEFAULT).build()))
        }
        return b.build()
    }

    /** The series' chosen audio language (set by the page for VLC: PlayerActivity.alang, e.g. "ara,ar"). */
    private fun preferredAudio(): Array<String>? = runCatching {
        val v = Class.forName("app.qanawat.tv.PlayerActivity").getField("alang").get(null) as String?
        v?.split(',')?.map { it.trim() }?.filter { it.isNotEmpty() }?.toTypedArray()?.takeIf { it.isNotEmpty() }
    }.getOrNull()

    // ---------------------------------------------------------------- the frame

    private fun text(t: String, size: Float, bold: Boolean = false, color: Int = Color.WHITE) = TextView(this).apply {
        text = t; textSize = size; setTextColor(color); if (bold) typeface = Typeface.DEFAULT_BOLD; includeFontPadding = false
    }

    /** A button: pill with a focus ring for the remote. */
    private fun button(label: String, size: Float = 14f, round: Boolean = false, go: () -> Unit) = text(label, size, true).apply {
        gravity = Gravity.CENTER; isFocusable = true; isClickable = true
        setPadding(dp(if (round) 0 else 14), dp(8), dp(if (round) 0 else 14), dp(8))
        val normal = GradientDrawable().apply { cornerRadius = dp(if (round) 60 else 10).toFloat(); setColor(Color.TRANSPARENT) }
        val focused = GradientDrawable().apply { cornerRadius = dp(if (round) 60 else 10).toFloat(); setColor(Color.parseColor("#33FFFFFF")); setStroke(dp(2), Color.WHITE) }
        background = StateListDrawable().apply {
            addState(intArrayOf(android.R.attr.state_focused), focused); addState(intArrayOf(android.R.attr.state_pressed), focused); addState(intArrayOf(), normal)
        }
        setOnClickListener { go(); poke() }
    }

    /** An icon button (same focus ring as the others). Its name shows in a small hint when the remote selects it,
     *  or on a long press; screen readers read it too. */
    private fun iconButton(icon: Icon, label: () -> String, size: Int = 48, iconSize: Int = 26, go: () -> Unit) = ImageView(this).apply {
        setImageDrawable(icon); scaleType = ImageView.ScaleType.FIT_CENTER
        val pad = dp((size - iconSize) / 2); setPadding(pad, pad, pad, pad)
        isFocusable = true; isClickable = true; contentDescription = label()
        val normal = GradientDrawable().apply { shape = GradientDrawable.OVAL; setColor(Color.TRANSPARENT) }
        val focused = GradientDrawable().apply { shape = GradientDrawable.OVAL; setColor(Color.parseColor("#33FFFFFF")); setStroke(dp(2), Color.WHITE) }
        background = StateListDrawable().apply {
            addState(intArrayOf(android.R.attr.state_focused), focused); addState(intArrayOf(android.R.attr.state_pressed), focused); addState(intArrayOf(), normal)
        }
        setOnClickListener { go(); poke() }
        setOnLongClickListener { showHint(label()); true }
        setOnFocusChangeListener { _, f -> if (f && isTv) showHint(label()) }
    }
    private fun iconButton(kind: String, label: String, size: Int = 48, iconSize: Int = 26, go: () -> Unit) = iconButton(Icon(kind), { label }, size, iconSize, go)
    private val hideHint = Runnable { hint.animate().alpha(0f).setDuration(200).start() }
    private fun showHint(t: String) {
        hint.text = t; hint.animate().cancel(); hint.alpha = 1f
        ui.removeCallbacks(hideHint); ui.postDelayed(hideHint, 1800)
    }

    private fun buildUi() {
        val root = FrameLayout(this).apply { setBackgroundColor(Color.BLACK) }
        stage = FrameLayout(this)
        surface = SurfaceView(this)
        stage.addView(surface, FrameLayout.LayoutParams(MATCH_PARENT, MATCH_PARENT, Gravity.CENTER))
        stage.addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ -> layoutVideo() }
        root.addView(stage, FrameLayout.LayoutParams(MATCH_PARENT, MATCH_PARENT))

        spinner = ProgressBar(this).apply { indeterminateTintList = ColorStateList.valueOf(Color.parseColor(RED)); visibility = View.GONE }
        root.addView(spinner, FrameLayout.LayoutParams(dp(56), dp(56), Gravity.CENTER))

        // controls (Netflix-like): top title, centre transport, bottom time bar + buttons
        ctrl = FrameLayout(this).apply { isClickable = true; setOnClickListener { toggleCtrl() } }
        val topScrim = View(this).apply { background = GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, intArrayOf(Color.parseColor("#D9000000"), Color.TRANSPARENT)) }
        val botScrim = View(this).apply { background = GradientDrawable(GradientDrawable.Orientation.BOTTOM_TOP, intArrayOf(Color.parseColor("#E6000000"), Color.TRANSPARENT)) }
        ctrl.addView(topScrim, FrameLayout.LayoutParams(MATCH_PARENT, dp(120), Gravity.TOP))
        ctrl.addView(botScrim, FrameLayout.LayoutParams(MATCH_PARENT, dp(190), Gravity.BOTTOM))

        val top = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; layoutDirection = View.LAYOUT_DIRECTION_RTL; setPadding(dp(12), dp(14), dp(12), 0) }
        top.addView(iconButton("close", "إغلاق") { finishWithResult(false) }, LinearLayout.LayoutParams(dp(48), dp(48)))
        val titles = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(8), 0, dp(8), 0) }
        titleView = text("", 18f, true).apply { maxLines = 1; ellipsize = android.text.TextUtils.TruncateAt.END; textDirection = View.TEXT_DIRECTION_ANY_RTL }
        subView = text("", 13.5f, false, Color.parseColor("#CCCCCC")).apply { maxLines = 1; ellipsize = android.text.TextUtils.TruncateAt.END; textDirection = View.TEXT_DIRECTION_ANY_RTL }
        titles.addView(titleView); titles.addView(subView)
        top.addView(titles, LinearLayout.LayoutParams(0, WRAP_CONTENT, 1f))
        liveTag = text("● مباشر", 13f, true, Color.parseColor(RED)).apply { visibility = View.GONE }
        top.addView(liveTag)
        val topBtn = { LinearLayout.LayoutParams(dp(48), dp(48)).apply { leftMargin = dp(4); rightMargin = dp(4) } }
        if (Build.VERSION.SDK_INT >= 26 && !isTv) top.addView(iconButton("pip", "صورة داخل صورة") { popUp() }, topBtn())
        top.addView(iconButton("more", "المزيد: مؤقت النوم، الانتقال إلى وقت، حجم الصورة…") { gestures.showMenu() }, topBtn())
        ctrl.addView(top, FrameLayout.LayoutParams(MATCH_PARENT, WRAP_CONTENT, Gravity.TOP))

        val mid = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER }
        mid.addView(iconButton("back10", "رجوع 10 ثوانٍ", 76, 44) { player.seekBack(); gesturesHud() }, LinearLayout.LayoutParams(dp(76), dp(76)))
        playBtn = iconButton(playIcon, { if (player.playWhenReady) "إيقاف مؤقت" else "تشغيل" }, 96, 54) { player.playWhenReady = !player.playWhenReady }
        mid.addView(playBtn, LinearLayout.LayoutParams(dp(96), dp(96)).apply { leftMargin = dp(36); rightMargin = dp(36) })
        mid.addView(iconButton("fwd10", "تقديم 10 ثوانٍ", 76, 44) { player.seekForward(); gesturesHud() }, LinearLayout.LayoutParams(dp(76), dp(76)))
        ctrl.addView(mid, FrameLayout.LayoutParams(WRAP_CONTENT, WRAP_CONTENT, Gravity.CENTER))

        val bottom = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(16), 0, dp(16), dp(12)) }
        seekRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; layoutDirection = View.LAYOUT_DIRECTION_LTR }
        posText = text("0:00", 13f)
        durText = text("0:00", 13f)
        seek = SeekBar(this).apply {
            max = 1000; progressTintList = ColorStateList.valueOf(Color.parseColor(RED)); thumbTintList = ColorStateList.valueOf(Color.parseColor(RED))
            progressBackgroundTintList = ColorStateList.valueOf(Color.parseColor("#55FFFFFF")); secondaryProgressTintList = ColorStateList.valueOf(Color.parseColor("#99FFFFFF"))
            keyProgressIncrement = 10
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(s: SeekBar, p: Int, fromUser: Boolean) { if (fromUser){ val d = dur(); posText.text = VideoGestures.clock(d * p / 1000) ; poke() } }
                override fun onStartTrackingTouch(s: SeekBar) { dragging = true }
                override fun onStopTrackingTouch(s: SeekBar) { dragging = false; player.seekTo(dur() * s.progress / 1000) }
            })
            setOnKeyListener { _, code, ev -> if (ev.action == KeyEvent.ACTION_UP && (code == KeyEvent.KEYCODE_DPAD_LEFT || code == KeyEvent.KEYCODE_DPAD_RIGHT)){ player.seekTo(dur() * progress / 1000); false } else false }
        }
        seekRow.addView(posText); seekRow.addView(seek, LinearLayout.LayoutParams(0, WRAP_CONTENT, 1f)); seekRow.addView(durText)
        bottom.addView(seekRow)

        val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; layoutDirection = View.LAYOUT_DIRECTION_RTL }
        epsBtn = iconButton("episodes", "الحلقات") { showEpisodes() }
        nextBtn = iconButton("next", "الحلقة التالية") { playNext() }
        // one equal cell per control (a hidden control hides its cell, the others spread out)
        val cell = { v: View -> row.addView(FrameLayout(this).apply { addView(v, FrameLayout.LayoutParams(dp(52), dp(52), Gravity.CENTER)) }, LinearLayout.LayoutParams(0, dp(56), 1f)) }
        cell(epsBtn); cell(nextBtn)
        cell(iconButton("subs", "الصوت والترجمة") { showTracks() })
        cell(iconButton(Icon("speed"), { "السرعة " + fmt(speed) }) { showSpeed() })
        cell(iconButton("lock", "قفل الشاشة") { gestures.setLocked(true) })
        hint = text("", 13f, true).apply {
            alpha = 0f; gravity = Gravity.CENTER; setPadding(dp(12), dp(5), dp(12), dp(5)); textDirection = View.TEXT_DIRECTION_ANY_RTL
            background = GradientDrawable().apply { cornerRadius = dp(8).toFloat(); setColor(Color.parseColor("#CC000000")) }
        }
        bottom.addView(hint, LinearLayout.LayoutParams(WRAP_CONTENT, WRAP_CONTENT).apply { gravity = Gravity.CENTER_HORIZONTAL; topMargin = dp(4) })
        bottom.addView(row, LinearLayout.LayoutParams(MATCH_PARENT, WRAP_CONTENT).apply { topMargin = dp(2) })
        ctrl.addView(bottom, FrameLayout.LayoutParams(MATCH_PARENT, WRAP_CONTENT, Gravity.BOTTOM))

        // Grabit's gestures over the picture; touches that are not gestures reach the controls
        gestures = VideoGestures(this, object : VideoGestures.Controls {
            override fun position() = player.currentPosition
            override fun duration() = dur()
            override fun seekTo(ms: Long) = player.seekTo(ms)
            override fun playing() = player.isPlaying
            override fun play(on: Boolean) { player.playWhenReady = on }
            override fun speed(s: Float) { player.playbackParameters = PlaybackParameters(s) }
            override fun loop(on: Boolean) { player.repeatMode = if (on) Player.REPEAT_MODE_ONE else Player.REPEAT_MODE_OFF }
            override fun picture(mode: Int, zoom: Float) { pictureMode = mode; this@GPlayerActivity.zoom = zoom; layoutVideo() }
            override fun bottomBar() = if (ctrl.visibility == View.VISIBLE) dp(150) else 0
        })
        gestures.under = ctrl
        gestures.onLockChanged = { locked -> if (locked) hideCtrl() else showCtrl(true) }
        root.addView(gestures, FrameLayout.LayoutParams(MATCH_PARENT, MATCH_PARENT))
        root.addView(ctrl, FrameLayout.LayoutParams(MATCH_PARENT, MATCH_PARENT))
        gestures.bringToFront()
        setContentView(root)
        immersive()
    }

    private fun gesturesHud() = poke()
    private fun dur() = player.duration.takeIf { it != C.TIME_UNSET && it > 0 } ?: 0L

    private fun refreshTitles() {
        val i = player.currentMediaItemIndex
        val t = eps.getOrNull(i)?.title ?: ""
        if (series.isNotBlank()){ titleView.text = series; subView.text = t; subView.visibility = View.VISIBLE }
        else { titleView.text = t; subView.visibility = View.GONE }
        val hasNext = i < eps.size - 1
        (nextBtn.parent as View).visibility = if (hasNext) View.VISIBLE else View.GONE
        (epsBtn.parent as View).visibility = if (eps.size > 1) View.VISIBLE else View.GONE
    }

    private fun layoutVideo() {
        val vs = player.videoSize; val w = stage.width; val h = stage.height
        if (w == 0 || h == 0) return
        val lp = surface.layoutParams as FrameLayout.LayoutParams
        if (vs.width <= 0 || vs.height <= 0){ lp.width = MATCH_PARENT; lp.height = MATCH_PARENT }
        else {
            val ratio = vs.width * vs.pixelWidthHeightRatio / vs.height
            var vw: Int; var vh: Int
            when (pictureMode) {
                2 -> { vw = w; vh = h }                                                          // stretch
                1 -> if (w.toFloat() / h > ratio){ vw = w; vh = (w / ratio).toInt() } else { vh = h; vw = (h * ratio).toInt() }   // fill (crop)
                else -> if (w.toFloat() / h > ratio){ vh = h; vw = (h * ratio).toInt() } else { vw = w; vh = (w / ratio).toInt() } // fit
            }
            lp.width = (vw * zoom).toInt(); lp.height = (vh * zoom).toInt()
        }
        lp.gravity = Gravity.CENTER; surface.layoutParams = lp
    }

    // ---------------------------------------------------------------- showing / hiding the controls

    private val hideRun = Runnable { if (player.isPlaying && panel == null && !dragging) hideCtrl() }
    private fun poke() { ui.removeCallbacks(hideRun); ui.postDelayed(hideRun, 4500) }
    private fun hideSoon() = poke()
    private fun showCtrl(focusPlay: Boolean) {
        if (gestures.locked) return
        ctrl.visibility = View.VISIBLE; ctrl.alpha = 1f
        if (focusPlay && (isTv || currentFocus == null)) playBtn.requestFocus()
        poke()
    }
    private fun hideCtrl() { ui.removeCallbacks(hideRun); ctrl.visibility = View.GONE }
    private fun toggleCtrl() { if (ctrl.visibility == View.VISIBLE && panel == null) hideCtrl() else showCtrl(false) }

    private val tick = object : Runnable {
        override fun run() {
            if (isFinishing) return
            try { step() } catch (t: Throwable) { android.util.Log.w("GPlayer", "tick", t) }
            ui.postDelayed(this, 500)
        }
        private fun step() {
            val d = dur(); val p = player.currentPosition
            val live = player.isCurrentMediaItemLive
            liveTag.visibility = if (live) View.VISIBLE else View.GONE
            seekRow.visibility = if (live && d == 0L) View.INVISIBLE else View.VISIBLE
            if (!dragging && d > 0){ seek.progress = (p * 1000 / d).toInt(); seek.secondaryProgress = (player.bufferedPosition * 1000 / d).toInt() }
            if (!dragging) posText.text = VideoGestures.clock(p)
            durText.text = if (d > 0) "-" + VideoGestures.clock(d - p) else ""
            val i = player.currentMediaItemIndex
            if (d > 0 && p > d * 0.92) watched.add(i)
            // the next-episode card in the last 25 seconds
            if (i < eps.size - 1 && d > 60_000 && d - p in 1..25_000 && nextCard == null && nextDismissed != i && !live) showNext()
            nextCard?.let { (it.tag as? TextView)?.text = "▶  الحلقة التالية خلال ${max(0, (d - p) / 1000)}" }
        }
    }

    // ---------------------------------------------------------------- next episode

    private fun playNext() { if (player.hasNextMediaItem()){ watched.add(player.currentMediaItemIndex); player.seekToNextMediaItem(); player.playWhenReady = true } }

    private fun showNext() {
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; layoutDirection = View.LAYOUT_DIRECTION_RTL
            background = GradientDrawable().apply { cornerRadius = dp(10).toFloat(); setColor(Color.parseColor("#F01E1E1E")) }
            setPadding(dp(8), dp(8), dp(8), dp(8))
        }
        val go = button("▶  الحلقة التالية", 15f) { hideNext(); playNext() }.apply { setBackgroundColor(Color.WHITE); setTextColor(Color.BLACK) }
        card.tag = go
        card.addView(go)
        card.addView(button("✕", 15f) { nextDismissed = player.currentMediaItemIndex; hideNext() })
        (window.decorView as ViewGroup).findViewById<FrameLayout>(android.R.id.content).addView(card,
            FrameLayout.LayoutParams(WRAP_CONTENT, WRAP_CONTENT, Gravity.BOTTOM or Gravity.LEFT).apply { leftMargin = dp(24); bottomMargin = dp(120) })
        nextCard = card
        if (isTv) go.requestFocus()
    }
    private fun hideNext() { nextCard?.let { (it.parent as? ViewGroup)?.removeView(it) }; nextCard = null }

    // ---------------------------------------------------------------- side panels (episodes · audio & subtitles · speed)

    data class Row(val label: String, val on: Boolean, val go: () -> Unit)

    private fun sheet(title: String, sections: List<Pair<String, List<Row>>>) {
        closePanel()
        val wrap = FrameLayout(this).apply { setBackgroundColor(Color.parseColor("#99000000")); isClickable = true; setOnClickListener { closePanel() } }
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; layoutDirection = View.LAYOUT_DIRECTION_RTL; isClickable = true
            setBackgroundColor(Color.parseColor("#F2141414")); setPadding(dp(18), dp(18), dp(18), dp(18))
        }
        box.addView(text(title, 19f, true), LinearLayout.LayoutParams(MATCH_PARENT, WRAP_CONTENT).apply { bottomMargin = dp(10) })
        val list = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        var focus: View? = null
        for ((head, rows) in sections){
            if (head.isNotBlank()) list.addView(text(head, 13f, true, Color.parseColor("#AAAAAA")), LinearLayout.LayoutParams(MATCH_PARENT, WRAP_CONTENT).apply { topMargin = dp(12); bottomMargin = dp(4) })
            for (r in rows){
                val b = button((if (r.on) "✓  " else "     ") + r.label, 15f) { r.go(); closePanel() }.apply {
                    gravity = Gravity.CENTER_VERTICAL or Gravity.START; textDirection = View.TEXT_DIRECTION_ANY_RTL
                    if (r.on) setTextColor(Color.WHITE) else setTextColor(Color.parseColor("#DDDDDD"))
                    if (r.on) typeface = Typeface.DEFAULT_BOLD
                }
                list.addView(b, LinearLayout.LayoutParams(MATCH_PARENT, WRAP_CONTENT))
                if (r.on && focus == null) focus = b
            }
        }
        box.addView(ScrollView(this).apply { addView(list) }, LinearLayout.LayoutParams(MATCH_PARENT, 0, 1f))
        val wide = resources.configuration.screenWidthDp > 600
        wrap.addView(box, FrameLayout.LayoutParams(if (wide) dp(420) else MATCH_PARENT, MATCH_PARENT, Gravity.RIGHT))
        (window.decorView as ViewGroup).findViewById<FrameLayout>(android.R.id.content).addView(wrap, FrameLayout.LayoutParams(MATCH_PARENT, MATCH_PARENT))
        panel = wrap
        ui.removeCallbacks(hideRun)
        (focus ?: list.getChildAt(1) ?: list.getChildAt(0))?.requestFocus()
        focus?.post { (box.getChildAt(1) as ScrollView).smoothScrollTo(0, max(0, focus!!.top - dp(120))) }
    }
    private fun closePanel() { panel?.let { (it.parent as? ViewGroup)?.removeView(it) }; panel = null; poke() }

    private fun showEpisodes() {
        val cur = player.currentMediaItemIndex
        sheet(if (series.isNotBlank()) series else "الحلقات", listOf("" to eps.mapIndexed { i, e ->
            Row((if (i in watched) "✔ " else "") + (e.title.ifBlank { "الحلقة ${i + 1}" }), i == cur) { if (i != cur){ watched.let { }; player.seekTo(i, eps[i].start); player.playWhenReady = true } }
        }))
    }

    private fun showSpeed() {
        val speeds = listOf(0.5f, 0.75f, 1f, 1.25f, 1.5f, 1.75f, 2f)
        sheet("سرعة التشغيل", listOf("" to speeds.map { s -> Row(fmt(s) + if (s == 1f) "  (عادية)" else "", s == speed) { speed = s; player.playbackParameters = PlaybackParameters(s); showHint("السرعة " + fmt(s)) } }))
    }
    private fun fmt(s: Float) = if (s == s.toInt().toFloat()) "${s.toInt()}×" else "${s}×"

    private fun langName(code: String?, label: String?): String {
        if (!label.isNullOrBlank()) return label
        if (code.isNullOrBlank() || code == "und") return "غير محددة"
        return runCatching { java.util.Locale(code.substringBefore('-')).getDisplayLanguage(java.util.Locale("ar")) }.getOrNull()?.ifBlank { null } ?: code
    }

    private fun showTracks() {
        val groups = player.currentTracks.groups
        fun rows(type: Int): List<Row> = groups.filter { it.type == type }.flatMap { g ->
            (0 until g.length).filter { g.isTrackSupported(it) }.map { i ->
                val f = g.getTrackFormat(i)
                val extra = if (type == C.TRACK_TYPE_AUDIO && f.channelCount > 0) "  · ${if (f.channelCount >= 6) "5.1" else if (f.channelCount == 2) "ستيريو" else "${f.channelCount} قناة"}" else ""
                Row(langName(f.language, f.label) + extra, g.isTrackSelected(i)) {
                    player.trackSelectionParameters = player.trackSelectionParameters.buildUpon()
                        .setTrackTypeDisabled(type, false).setOverrideForType(TrackSelectionOverride(g.mediaTrackGroup, i)).build()
                }
            }
        }
        val audio = rows(C.TRACK_TYPE_AUDIO)
        val textOff = player.trackSelectionParameters.disabledTrackTypes.contains(C.TRACK_TYPE_TEXT) || groups.none { it.type == C.TRACK_TYPE_TEXT && it.isSelected }
        val subs = listOf(Row("إيقاف", textOff) {
            player.trackSelectionParameters = player.trackSelectionParameters.buildUpon().setTrackTypeDisabled(C.TRACK_TYPE_TEXT, true).build()
        }) + rows(C.TRACK_TYPE_TEXT)
        sheet("الصوت والترجمة", listOf(
            "الصوت" to audio.ifEmpty { listOf(Row("صوت واحد فقط في هذا الفيديو", true) {}) },
            "الترجمة" to subs,
        ))
    }

    // ---------------------------------------------------------------- remote control

    override fun dispatchKeyEvent(e: KeyEvent): Boolean {
        if (e.action != KeyEvent.ACTION_DOWN) return super.dispatchKeyEvent(e)
        when (e.keyCode) {
            KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE, KeyEvent.KEYCODE_SPACE -> { player.playWhenReady = !player.playWhenReady; showCtrl(false); return true }
            KeyEvent.KEYCODE_MEDIA_PLAY -> { player.playWhenReady = true; return true }
            KeyEvent.KEYCODE_MEDIA_PAUSE -> { player.playWhenReady = false; showCtrl(false); return true }
            KeyEvent.KEYCODE_MEDIA_NEXT -> { playNext(); return true }
            KeyEvent.KEYCODE_MEDIA_FAST_FORWARD -> { player.seekForward(); return true }
            KeyEvent.KEYCODE_MEDIA_REWIND -> { player.seekBack(); return true }
        }
        if (gestures.locked){ if (e.keyCode == KeyEvent.KEYCODE_BACK){ gestures.setLocked(false); return true }; return true }
        if (panel == null && ctrl.visibility != View.VISIBLE) {
            when (e.keyCode) {
                KeyEvent.KEYCODE_DPAD_LEFT -> { player.seekBack(); showCtrl(false); seek.requestFocus(); return true }
                KeyEvent.KEYCODE_DPAD_RIGHT -> { player.seekForward(); showCtrl(false); seek.requestFocus(); return true }
                KeyEvent.KEYCODE_DPAD_CENTER, KeyEvent.KEYCODE_ENTER, KeyEvent.KEYCODE_DPAD_UP, KeyEvent.KEYCODE_DPAD_DOWN -> { showCtrl(true); return true }
            }
        } else poke()
        return super.dispatchKeyEvent(e)
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        when {
            panel != null -> closePanel()
            nextCard != null && isTv -> hideNext()
            ctrl.visibility == View.VISIBLE && player.isPlaying -> hideCtrl()
            else -> finishWithResult(false)
        }
    }

    // ---------------------------------------------------------------- picture-in-picture, screen

    private fun popUp() {
        if (Build.VERSION.SDK_INT < 26) return
        val v = player.videoSize
        val r = if (v.width > 0 && v.height > 0) Rational(v.width, v.height).let { if (it.toFloat() > 2.39f) Rational(239, 100) else if (it.toFloat() < 0.42f) Rational(42, 100) else it } else Rational(16, 9)
        runCatching { hideCtrl(); enterPictureInPictureMode(PictureInPictureParams.Builder().setAspectRatio(r).build()) }
    }

    /** The small window: closing it (✕) only stops this screen, it is not destroyed. So a stop while in (or just out
     *  of) the small window means it was closed: the video stops and the player closes, keeping the position. */
    private var pipOn = false
    private var stopped = false
    override fun onStart() { super.onStart(); stopped = false }

    /** Back after another app covered the player (an adhan app, a call…): the sound kept going but on some devices the
     *  picture does not come back (the drawing surface was taken away, or the decoder waits for the next key frame).
     *  Re-attach the picture and jump to the same moment so a frame shows at once. */
    private var pausedAt = 0L
    override fun onPause() { super.onPause(); pausedAt = android.os.SystemClock.elapsedRealtime() }
    override fun onResume() {
        super.onResume()
        val away = if (pausedAt > 0) android.os.SystemClock.elapsedRealtime() - pausedAt else 0L
        pausedAt = 0
        if (away > 700 && ::player.isInitialized && !done) ui.postDelayed({ refreshPicture() }, 250)
    }
    private fun refreshPicture() = runCatching {
        if (done || player.playbackState == Player.STATE_IDLE || player.playbackState == Player.STATE_ENDED) return@runCatching
        if (!surface.holder.surface.isValid) return@runCatching      // surfaceCreated will attach it
        player.clearVideoSurface(); player.setVideoSurfaceView(surface)
        if (player.isCurrentMediaItemSeekable && !player.isCurrentMediaItemLive) player.seekTo(player.currentPosition)
        layoutVideo()
    }
    override fun onPictureInPictureModeChanged(inPip: Boolean, config: Configuration) {
        super.onPictureInPictureModeChanged(inPip, config)
        if (inPip) pipOn = true
        else ui.postDelayed({ if (stopped) closeFromPip() else pipOn = false }, 400)   // back to full screen, or closed (then onStop follows)
        gestures.visibility = if (inPip) View.GONE else View.VISIBLE
        if (inPip){ hideCtrl(); closePanel(); hideNext() } else showCtrl(false)
    }

    @Suppress("DEPRECATION")
    private fun immersive() {
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        if (Build.VERSION.SDK_INT >= 28) window.attributes = window.attributes.apply { layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES }
        window.decorView.systemUiVisibility = (View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or View.SYSTEM_UI_FLAG_FULLSCREEN or View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
            or View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION or View.SYSTEM_UI_FLAG_LAYOUT_STABLE)
    }
    override fun onWindowFocusChanged(has: Boolean) { super.onWindowFocusChanged(has); if (has) immersive() }

    // ---------------------------------------------------------------- the result (like the VLC player's, plus the season)

    private var done = false
    private fun finishWithResult(ended: Boolean) {
        if (done) return; done = true
        val i = player.currentMediaItemIndex
        val d = dur(); val p = if (ended) d else player.currentPosition
        result = JSONObject().put("index", i).put("pos", p).put("dur", d).put("ended", ended).put("fallback", fallback)
            .put("watched", JSONArray(watched.toList())).toString()
        setResult(RESULT_OK, Intent().putExtra("pos", p).putExtra("dur", d).putExtra("ended", ended))
        finish()
    }

    override fun onStop() {
        super.onStop(); stopped = true
        if (!::player.isInitialized) return
        if (pipOn || isInPictureInPictureMode) closeFromPip() else player.pause()
    }
    private fun closeFromPip() { if (done) return; runCatching { player.pause() }; finishWithResult(false) }

    /** A new video while this screen is still open (e.g. in the small window): it replaces the one playing, here.
     *  (The screen is single-instance, so Android hands the new video to this one instead of opening another.) */
    override fun onNewIntent(i: Intent) {
        super.onNewIntent(i); setIntent(i)
        if (!::player.isInitialized) return
        runCatching {
            eps = emptyList(); series = ""; readQueue()
            if (eps.isEmpty()) return
            val start = i.getIntExtra("gpIndex", startIndex).coerceIn(0, eps.size - 1)
            watched.clear(); fallback = false; done = false; result = null
            player.stop(); player.setMediaItems(eps.map { item(it) }, start, eps[start].start)
            player.prepare(); player.playWhenReady = true
            closePanel(); hideNext(); refreshTitles()
            if (!isInPictureInPictureMode) showCtrl(true)
        }.onFailure { finishWithResult(false) }
    }
    override fun onDestroy() {
        super.onDestroy()
        ui.removeCallbacksAndMessages(null)
        if (::player.isInitialized){ if (!done){ done = true; result = JSONObject().put("index", player.currentMediaItemIndex).put("pos", player.currentPosition).put("dur", dur()).put("ended", false).put("fallback", fallback).put("watched", JSONArray(watched.toList())).toString() }; player.release() }
    }
}
