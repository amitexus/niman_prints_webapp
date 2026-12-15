
'use client';

import { useState, type ReactNode } from 'react';
import { Menu, Gift } from 'lucide-react';
import { Sidebar } from '@/components/sidebar';

interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div className="min-h-dvh overflow-x-hidden bg-canvas">
      <Sidebar
        mobileOpen={mobileMenuOpen}
        onClose={() => setMobileMenuOpen(false)}
        collapsed={collapsed}
        onToggleCollapse={() => setCollapsed(!collapsed)}
      />

      <div
        className={`min-w-0 min-h-dvh transition-[padding] duration-200 ${
          collapsed ? 'lg:pl-[82px]' : 'lg:pl-[258px]'
        }`}
      >
        <header className="sticky top-0 z-30 flex h-14 shrink-0 items-center gap-3 border-b border-line bg-[#0d1019] px-4 lg:hidden">
          <button
            type="button"
            onClick={() => setMobileMenuOpen(true)}
            aria-label="Open navigation menu"
            aria-expanded={mobileMenuOpen}
            className="grid h-9 w-9 place-items-center rounded-lg text-slate-300 hover:bg-white/5 hover:text-white"
          >
            <Menu size={21} />
          </button>

          <div className="flex items-center gap-2">
            <div className="grid h-8 w-8 place-items-center rounded-lg bg-gradient-to-br from-violet-400 to-indigo-600">
              <Gift size={16} className="text-white" />
            </div>

            <div>
              <p className="text-sm font-bold tracking-wider text-white">
                NIMAN<span className="text-violet-300">.</span>
              </p>
              <p className="text-[8px] font-semibold tracking-[.18em] text-slate-500">
                PRINTS BUSINESS OS
              </p>
            </div>
          </div>
        </header>

        <main className="min-w-0 w-full">
          {children}
        </main>
      </div>
    </div>
  );
}
