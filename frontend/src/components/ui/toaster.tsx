import { useEffect, useRef, useState, useSyncExternalStore, type KeyboardEvent } from "react"
import { useRouter } from "@tanstack/react-router"
import { CircleCheck, CircleX, Info, TriangleAlert, X, type LucideIcon } from "lucide-react"
import { cn } from "cn"
import {
  dismissToast,
  getToasts,
  subscribeToToasts,
  type Toast,
  type ToastTone,
} from "@/lib/toast"

/**
 * Draws the toasts from lib/toast.ts in the bottom-right corner.
 * Mounted once in the app shell. To show a toast, call `toast()`, not this.
 */

/** Matches the exit animation below (duration-150) */
const EXIT_MS = 150

const TONES: Record<ToastTone, { Icon: LucideIcon; icon: string; bar: string }> = {
  info: {
    Icon: Info,
    icon: "text-primary-600 dark:text-primary-400",
    bar: "bg-primary-600 dark:bg-primary-400",
  },
  success: { Icon: CircleCheck, icon: "text-gain-foreground", bar: "bg-gain" },
  warning: { Icon: TriangleAlert, icon: "text-warning-foreground", bar: "bg-warning" },
  error: { Icon: CircleX, icon: "text-loss-foreground", bar: "bg-loss" },
}

function useToasts(): Toast[] {
  return useSyncExternalStore(subscribeToToasts, getToasts, getToasts)
}

export function Toaster() {
  const toasts = useToasts()

  return (
    <section
      aria-label="Notifications"
      className={cn(
        "pointer-events-none fixed inset-x-4 bottom-4 z-50 sm:left-auto sm:right-6 sm:bottom-6 sm:w-[360px]",
        // In dev, sit above the TanStack Router devtools button in the same corner
        import.meta.env.DEV && "bottom-16 sm:bottom-16"
      )}
    >
      {/* Newest at the bottom, closest to where it came in */}
      <ol aria-live="polite" className="flex flex-col gap-2">
        {toasts.map((item) => (
          <ToastItem key={item.id} toast={item} />
        ))}
      </ol>
    </section>
  )
}

function ToastItem({ toast }: { toast: Toast }) {
  const router = useRouter()
  const [closing, setClosing] = useState(false)
  const exitTimer = useRef<ReturnType<typeof setTimeout> | null>(null)

  const { Icon, icon, bar } = TONES[toast.tone]

  // Don't leave a timer running if the toast is removed some other way
  useEffect(() => {
    return () => {
      if (exitTimer.current) clearTimeout(exitTimer.current)
    }
  }, [])

  function close() {
    if (closing) return

    setClosing(true)
    exitTimer.current = setTimeout(() => dismissToast(toast.id), EXIT_MS)
  }

  function runAction() {
    const action = toast.action
    if (!action) return

    if (action.onClick) action.onClick()
    if (action.href) router.history.push(action.href)

    close()
  }

  function handleKeyDown(event: KeyboardEvent<HTMLLIElement>) {
    if (event.key === "Escape") {
      event.stopPropagation()
      close()
    }
  }

  return (
    <li
      // Errors interrupt the screen reader; everything else waits its turn
      role={toast.tone === "error" ? "alert" : "status"}
      onKeyDown={handleKeyDown}
      className={cn(
        "group/toast pointer-events-auto relative flex gap-[12px] overflow-hidden rounded-lg border border-border bg-card p-[14px] pr-[40px] shadow-lg",
        "animate-in fade-in-0 slide-in-from-bottom-2 duration-200 motion-reduce:animate-none",
        closing && "animate-out fade-out-0 slide-out-to-right-8 fill-mode-forwards duration-150 motion-reduce:hidden"
      )}
    >
      <Icon className={cn("mt-[1px] size-[16px] shrink-0", icon)} aria-hidden="true" />

      <div className="flex min-w-0 flex-col gap-[4px]">
        <p className="text-base/[16px] font-semibold text-foreground">{toast.title}</p>

        {toast.message && (
          <p className="text-md/[17px] break-words text-muted-foreground">{toast.message}</p>
        )}

        {toast.action && (
          <button
            type="button"
            onClick={runAction}
            className="mt-[4px] self-start text-md/[15px] font-medium text-primary-600 hover:underline dark:text-primary-400"
          >
            {toast.action.label}
          </button>
        )}
      </div>

      <button
        type="button"
        onClick={close}
        aria-label="Dismiss notification"
        className="absolute top-[10px] right-[10px] rounded-md p-[4px] text-muted-foreground opacity-60 transition-opacity hover:bg-accent hover:text-foreground hover:opacity-100 focus-visible:opacity-100 group-hover/toast:opacity-100"
      >
        <X className="size-[14px]" aria-hidden="true" />
      </button>

      {toast.duration !== null && (
        <span
          // A new key restarts the countdown when the same toast is shown again
          key={toast.version}
          aria-hidden="true"
          onAnimationEnd={(event) => {
            event.stopPropagation()
            close()
          }}
          className={cn(
            "absolute inset-x-0 bottom-0 h-[2px] origin-left opacity-40",
            // Hovering or tabbing into the toast pauses the countdown
            "group-hover/toast:[animation-play-state:paused] group-focus-within/toast:[animation-play-state:paused]",
            // With reduced motion the bar is hidden but still keeps time
            "motion-reduce:opacity-0",
            bar
          )}
          // Not the `animation` shorthand: it would reset animation-play-state and undo the pause
          style={{
            animationName: "toast-countdown",
            animationDuration: `${toast.duration}ms`,
            animationTimingFunction: "linear",
            animationFillMode: "forwards",
          }}
        />
      )}
    </li>
  )
}
