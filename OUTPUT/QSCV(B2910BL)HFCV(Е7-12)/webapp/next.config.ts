import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  // Движок Prisma (.dll.node) в standalone-сборке: включаем сгенерированный
  // клиент в трассировку файлов, иначе node .next/standalone/server.js
  // не найдёт query engine (актуально для лаунчера Windows, launcher/launcher.ps1).
  outputFileTracingIncludes: {
    "/**": ["./node_modules/.prisma/client/**"],
  },
  // Сборка проверяет типы (ignoreBuildErrors убран: tsc --noEmit чист,
  // включая noImplicitAny). Веб-приложение — часть продукта, типизация
  // обязательна.
  reactStrictMode: false,
};

export default nextConfig;
