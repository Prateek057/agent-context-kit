plugins {
    id("org.springframework.boot") version "3.3.4"
    kotlin("jvm") version "1.9.25"
}
kotlin { jvmToolchain(21) }
dependencies {
    implementation("org.springframework.boot:spring-boot-starter-web")
    implementation("org.springframework.boot:spring-boot-starter-actuator")
    testImplementation("io.mockk:mockk:1.13.12")
}
