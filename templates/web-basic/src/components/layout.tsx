import { NavLink, Outlet } from 'react-router'
import { ThemeToggle } from '@/components/theme-toggle'
import { site } from '@/config/site'

export function Layout() {
  return (
    <div className="flex min-h-svh flex-col">
      <title>{site.name}</title>
      <meta name="description" content={site.description} />
      <header className="border-b">
        <div className="mx-auto flex h-14 max-w-4xl items-center gap-6 px-4">
          <NavLink to="/" className="min-w-0 truncate font-semibold">
            {site.name}
          </NavLink>
          <nav className="flex flex-1 gap-4 text-sm">
            {site.nav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  isActive ? 'text-foreground' : 'text-muted-foreground hover:text-foreground'
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
          <ThemeToggle />
        </div>
      </header>
      <main className="mx-auto w-full max-w-4xl flex-1 px-4 py-10">
        <Outlet />
      </main>
    </div>
  )
}
