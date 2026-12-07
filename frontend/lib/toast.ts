/**
 * Toast notifications: small messages that pop up in the bottom-right corner and go away on their own.
 *
 * Call `toast()` (or `toast.success()`, `toast.error()`, ...) from anywhere: a component, a
 * mutation callback, a WebSocket handler. It does not need to be inside React. The
 * <Toaster /> mounted in the app shell draws whatever is in this store.
 *
 * @example
 * toast.success('MomentumAlpha paused')
 * toast.error("Couldn't stop the strategy", { message: 'The daemon did not respond.' })
 * toast({ title: 'Deployment finished', tone: 'info', action: { label: 'View', href: '/deployments' } })
 */

export type ToastTone = 'info' | 'success' | 'warning' | 'error';

export type ToastAction = {
    label: string;
    /** An in-app path like "/deployments". Clicking it navigates there and closes the toast */
    href?: string;
    /** Runs on click, then the toast closes */
    onClick?: () => void;
};

export type ToastOptions = {
    /** Showing a toast with an id that is already on screen replaces it instead of adding a second one */
    id?: string;
    title: string;
    message?: string;
    tone?: ToastTone;
    /** Milliseconds before it closes on its own. null keeps it until the user closes it */
    duration?: number | null;
    action?: ToastAction;
};

export type Toast = {
    id: string;
    title: string;
    message?: string;
    tone: ToastTone;
    duration: number | null;
    action?: ToastAction;
    /** Bumped whenever the toast is shown again, so its countdown restarts */
    version: number;
};

/** More than this and the oldest toast makes room */
export const MAX_TOASTS = 5;

/**
 * How long each kind stays up. Errors stay until closed: on a trading platform
 * a failure is something the user has to see.
 */
export const DEFAULT_DURATION: Record<ToastTone, number | null> = {
    info: 5000,
    success: 5000,
    warning: 8000,
    error: null,
};

/* ---------- The store ----------
 * A plain list plus a set of listeners. React reads it through useSyncExternalStore
 * (see useToasts in the Toaster component). */

let toasts: Toast[] = [];
let nextId = 1;
const listeners = new Set<() => void>();

function emit(): void {
    for (const listener of listeners) {
        listener();
    }
}

/** Lets React (or a test) know when the list changes. Returns the unsubscribe function */
export function subscribeToToasts(listener: () => void): () => void {
    listeners.add(listener);

    return () => {
        listeners.delete(listener);
    };
}

/** The toasts on screen, oldest first. The array is replaced, never mutated, on every change */
export function getToasts(): Toast[] {
    return toasts;
}

/* ---------- Showing and closing ---------- */

function show(options: ToastOptions): string {
    const tone = options.tone ?? 'info';
    const id = options.id ?? `toast-${nextId++}`;

    let duration = DEFAULT_DURATION[tone];
    if (options.duration !== undefined) {
        duration = options.duration;
    }

    const existing = toasts.find((item) => item.id === id);

    const next: Toast = {
        id,
        title: options.title,
        message: options.message,
        tone,
        duration,
        action: options.action,
        version: existing ? existing.version + 1 : 1,
    };

    if (existing) {
        // Same id: update it where it is, so the stack doesn't jump around
        toasts = toasts.map((item) => (item.id === id ? next : item));
    } else {
        toasts = [...toasts, next];

        if (toasts.length > MAX_TOASTS) {
            toasts = toasts.slice(toasts.length - MAX_TOASTS);
        }
    }

    emit();

    return id;
}

type ToneShortcut = (title: string, options?: Omit<ToastOptions, 'title' | 'tone'>) => string;

type ToastFunction = ((options: ToastOptions) => string) & {
    info: ToneShortcut;
    success: ToneShortcut;
    warning: ToneShortcut;
    error: ToneShortcut;
};

function shortcut(tone: ToastTone): ToneShortcut {
    return (title, options) => show({ ...options, title, tone });
}

/**
 * Shows a toast and returns its id, which you can pass to dismissToast()
 */
export const toast: ToastFunction = Object.assign(show, {
    info: shortcut('info'),
    success: shortcut('success'),
    warning: shortcut('warning'),
    error: shortcut('error'),
});

/** Closes one toast. Unknown ids are ignored */
export function dismissToast(id: string): void {
    const remaining = toasts.filter((item) => item.id !== id);

    if (remaining.length !== toasts.length) {
        toasts = remaining;
        emit();
    }
}

/** Closes every toast, e.g. when the user logs out */
export function dismissAllToasts(): void {
    if (toasts.length > 0) {
        toasts = [];
        emit();
    }
}
