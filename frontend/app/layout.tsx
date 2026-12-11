import "@fontsource-variable/inter/index.css";
import "./globals.css";
import Shell from "@/components/shell";
export const metadata = {
  title: { default: "InsureIQ · Overview", template: "%s · InsureIQ" },
  description: "Explore medical charges and explainable regression models.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <script
          dangerouslySetInnerHTML={{
            __html:
              "try{document.documentElement.dataset.theme=localStorage.getItem('theme')||'light'}catch{}",
          }}
        />
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
