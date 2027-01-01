repositories {
    google { metadataSources { mavenPom(); artifact() } }
    maven("https://repo1.maven.org/maven2") { metadataSources { mavenPom(); artifact() } }
}
val lib by configurations.creating {
    isTransitive = true
    exclude(group = "org.jetbrains.kotlin")
    attributes {
        attribute(TargetJvmEnvironment.TARGET_JVM_ENVIRONMENT_ATTRIBUTE, objects.named(TargetJvmEnvironment.ANDROID))
        attribute(Usage.USAGE_ATTRIBUTE, objects.named(Usage.JAVA_RUNTIME))
        attribute(Category.CATEGORY_ATTRIBUTE, objects.named(Category.LIBRARY))
    }
}
dependencies {
    lib("androidx.media3:media3-exoplayer:1.4.1")
    lib("androidx.media3:media3-exoplayer-hls:1.4.1")
}
tasks.register<Copy>("grab") { from(lib); into("libs") }
