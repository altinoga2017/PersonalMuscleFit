plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}
android {
    namespace = "com.personal.musclefit"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.personal.musclefit"
        applicationIdSuffix = ".stabilitypreview"
        minSdk = 24
        targetSdk = 35
        versionCode = 13
        versionName = "1.0-alpha13"
    }
    buildFeatures { compose = true }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
}
dependencies {
    implementation(platform("androidx.compose:compose-bom:2025.04.01"))
    implementation("androidx.activity:activity-compose:1.10.1")
    implementation("androidx.compose.material3:material3")
    implementation("io.github.sceneview:sceneview:2.3.0")
}
