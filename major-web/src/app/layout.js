// layout.js (fixed)
import './globals.css'
import { Inter } from 'next/font/google'
import { ThemeProvider } from '@/components/theme/ThemeProvider'
import { AuthProvider } from '@/components/auth/AuthProvider'
import { Toaster } from 'react-hot-toast'
import { Navbar } from '@/components/layout/Navbar'
import '@/lib/i18n';
import I18nProvider from '@/lib/I18nProvider';

const inter = Inter({ subsets: ['latin'] })

export const metadata = {
  title: 'Next.js Hackathon Template',
  description: 'A comprehensive Next.js template for hackathons with authentication, responsive design, and modern UI',
}


export default function RootLayout({ children }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body
        className={` antialiased overflow-y-hidden `} // <-- Add background color
      >
        <ThemeProvider
          attribute="class"
          defaultTheme="system"
          enableSystem
          disableTransitionOnChange
        >
          <AuthProvider>
            <I18nProvider>
              <div className="flex flex-col h-screen overflow-x-hidden">
                <Toaster
                  position="top-right"
                  toastOptions={{
                    duration: 4000,
                    style: {
                      background: "var(--background)",
                      color: "var(--foreground)",
                      border: "1px solid var(--border)",
                    },
                  }}
                />
                <Navbar />
                <main className="flex-1 overflow-y-auto overflow-x-hidden">
              {children}
            </main>
                
              </div>
            </I18nProvider>
          </AuthProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}