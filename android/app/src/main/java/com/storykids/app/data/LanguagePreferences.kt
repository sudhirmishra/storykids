package com.storykids.app.data

import android.content.Context

class LanguagePreferences(context: Context) {
    private val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)

    fun getPreferredLanguage(defaultLang: String = "en"): String =
        prefs.getString(KEY_LANG, defaultLang) ?: defaultLang

    fun setPreferredLanguage(langCode: String) {
        prefs.edit().putString(KEY_LANG, langCode).apply()
    }

    companion object {
        private const val PREFS_NAME = "storykids_prefs"
        private const val KEY_LANG = "storykids_lang"
    }
}
