package com.storykids.app.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

object StoryKidsColors {
    val BgOuter = Color(0xFFF5EAD8)
    val BgApp = Color(0xFFFFF9F0)
    val Surface = Color(0xFFFFFFFF)
    val Ink = Color(0xFF222634)
    val Muted = Color(0xFF6B7280)
    val Sun = Color(0xFFFF9F1C)
    val SunDeep = Color(0xFFF07B00)
    val SunSoft = Color(0xFFFFF0D1)
    val HighlightBg = Color(0xFFFDE047)
    val HighlightRing = Color(0xFFF59E0B)
    val TapBg = Color(0xFFCCFBF1)
    val TapInk = Color(0xFF0F766E)
    val Teal = Color(0xFF14B8A6)
    val Coral = Color(0xFFFF6B6B)
    val Border = Color(0xFFEFE3D2)
    val PillTrack = Color(0xFFF3E8D7)
    val PillInk = Color(0xFF5C5144)
    val SpokenInk = Color(0xFF4B5563)
}

private val LightColors = lightColorScheme(
    primary = StoryKidsColors.Sun,
    onPrimary = Color.White,
    primaryContainer = StoryKidsColors.SunSoft,
    onPrimaryContainer = StoryKidsColors.Ink,
    secondary = StoryKidsColors.Teal,
    onSecondary = Color.White,
    secondaryContainer = StoryKidsColors.TapBg,
    onSecondaryContainer = StoryKidsColors.TapInk,
    background = StoryKidsColors.BgApp,
    onBackground = StoryKidsColors.Ink,
    surface = StoryKidsColors.Surface,
    onSurface = StoryKidsColors.Ink,
    surfaceVariant = StoryKidsColors.PillTrack,
    onSurfaceVariant = StoryKidsColors.Muted,
    outline = StoryKidsColors.Border,
)

private val StoryKidsTypography = Typography(
    headlineMedium = TextStyle(
        fontWeight = FontWeight.ExtraBold,
        fontSize = 24.sp,
        lineHeight = 30.sp,
        color = StoryKidsColors.Ink,
    ),
    titleLarge = TextStyle(
        fontWeight = FontWeight.Bold,
        fontSize = 20.sp,
        lineHeight = 26.sp,
        color = StoryKidsColors.Ink,
    ),
    titleMedium = TextStyle(
        fontWeight = FontWeight.Bold,
        fontSize = 17.sp,
        lineHeight = 22.sp,
        color = StoryKidsColors.Ink,
    ),
    bodyLarge = TextStyle(
        fontWeight = FontWeight.SemiBold,
        fontSize = 17.sp,
        lineHeight = 26.sp,
        color = StoryKidsColors.Ink,
    ),
    bodyMedium = TextStyle(
        fontWeight = FontWeight.Medium,
        fontSize = 14.sp,
        lineHeight = 20.sp,
        color = StoryKidsColors.Muted,
    ),
    labelMedium = TextStyle(
        fontWeight = FontWeight.Bold,
        fontSize = 12.sp,
        lineHeight = 16.sp,
        color = StoryKidsColors.PillInk,
    ),
)

@Composable
fun StoryKidsTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = LightColors,
        typography = StoryKidsTypography,
        content = content,
    )
}
