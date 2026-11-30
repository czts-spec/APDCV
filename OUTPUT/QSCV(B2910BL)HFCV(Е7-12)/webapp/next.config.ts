import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  // Сборка проверяет типы (ignoreBuildErrors убран: tsc --noEmit чист,
  // включая noImplicitAny). Веб-приложение — часть продукта, типизация
  // обязательна.
  reactStrictMode: false,
};

export default nextConfig;
