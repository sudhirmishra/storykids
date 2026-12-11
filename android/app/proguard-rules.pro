# Keep kotlinx.serialization models and generated serializers
-keepattributes *Annotation*, InnerClasses
-dontnote kotlinx.serialization.AnnotationsKt
-keepclassmembers class kotlinx.serialization.json.** {
    *** Companion;
}
-keepclasseswithmembers class kotlinx.serialization.json.** {
    kotlinx.serialization.KSerializer serializer(...);
}
-keep,includedescriptorclasses class com.storykids.app.data.**$$serializer { *; }
-keepclassmembers class com.storykids.app.data.** {
    *** Companion;
}
-keepclasseswithmembers class com.storykids.app.data.** {
    kotlinx.serialization.KSerializer serializer(...);
}
