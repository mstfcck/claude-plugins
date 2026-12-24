package com.example.tvplayer

import android.os.Bundle
import androidx.fragment.app.FragmentActivity
import androidx.media3.common.MediaItem
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.ui.PlayerView

class MainActivity : FragmentActivity() {
    private lateinit var player: ExoPlayer

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val view = PlayerView(this)
        setContentView(view)
        player = ExoPlayer.Builder(this).build()
        view.player = player
        player.setMediaItem(MediaItem.fromUri(intent.getStringExtra("url") ?: DEMO_URL))
        player.prepare()
        player.play()
    }

    companion object {
        const val DEMO_URL = "http://example.com/demo.m3u8"
    }
}
