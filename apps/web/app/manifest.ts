import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "AI Course Tutor",
    short_name: "Tutor",
    description: "A low-bandwidth AI tutor for core school learning.",
    start_url: "/",
    display: "standalone",
    background_color: "#f6f3ec",
    theme_color: "#42675a",
    icons: [
      {
        src: "/icon.svg",
        sizes: "any",
        type: "image/svg+xml"
      }
    ]
  };
}
