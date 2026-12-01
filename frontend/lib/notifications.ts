/**
 * Turns backend notifications into toasts.
 *
 * The `Notification` type mirrors `Notification` in backend/app/modules/notifications/schemas.py
 * (branch 101_Add_notifications_module). Keep them in sync when either side changes.
 *
 * Nothing pushes notifications to the browser yet. When the backend does (for example by
 * publishing on the streams WebSocket), call showNotification() for each one that arrives.
 */

import { toast, type ToastOptions, type ToastTone } from './toast';

/** Mirrors NotificationType in backend/app/modules/notifications/models.py */
export const NOTIFICATION_TYPES = ['deployment_complete', 'strategy_shared'] as const;
export type NotificationType = (typeof NOTIFICATION_TYPES)[number];

export type Notification = {
    id: string;
    user_id: string;
    /** A plain string too, so a type added on the backend first still shows up */
    type: NotificationType | (string & {});
    title: string;
    message: string | null;
    /**
     * Related ids and links. If it has `link` with an in-app path ("/deployments/123"),
     * the toast gets a button that goes there.
     */
    data: Record<string, unknown> | null;
    /** null means unread */
    read_at: string | null;
    created_at: string;
};

/** How each kind of notification looks. Add a line here when the backend adds a type */
const PRESENTATION: Record<NotificationType, { tone: ToastTone; actionLabel: string }> = {
    deployment_complete: { tone: 'success', actionLabel: 'View deployment' },
    strategy_shared: { tone: 'info', actionLabel: 'Open strategy' },
};

const FALLBACK = { tone: 'info' as ToastTone, actionLabel: 'View' };

function isKnownType(type: string): type is NotificationType {
    return (NOTIFICATION_TYPES as readonly string[]).includes(type);
}

/**
 * Reads an in-app link out of the notification's data. Only paths starting with a single "/"
 * are used, so a notification can never send the user to another website.
 */
export function notificationLink(notification: Notification): string | null {
    const link = notification.data?.link;

    if (typeof link !== 'string') return null;
    if (!link.startsWith('/') || link.startsWith('//')) return null;

    return link;
}

/**
 * Works out what toast to show for a notification
 * @example notificationToToast({ type: 'deployment_complete', title: 'MomentumAlpha is live', ... })
 *          => { id: 'notification-…', title: 'MomentumAlpha is live', tone: 'success', ... }
 */
export function notificationToToast(notification: Notification): ToastOptions {
    let presentation = FALLBACK;
    if (isKnownType(notification.type)) {
        presentation = PRESENTATION[notification.type];
    }

    const options: ToastOptions = {
        // The notification's own id, so the same notification delivered twice shows once
        id: `notification-${notification.id}`,
        title: notification.title,
        tone: presentation.tone,
    };

    if (notification.message) {
        options.message = notification.message;
    }

    const link = notificationLink(notification);
    if (link) {
        options.action = { label: presentation.actionLabel, href: link };
    }

    return options;
}

/** Pops a toast for a backend notification and returns the toast's id */
export function showNotification(notification: Notification): string {
    return toast(notificationToToast(notification));
}
