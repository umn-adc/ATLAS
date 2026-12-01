import { afterEach, describe, expect, it, vi } from 'vitest';
import { DEFAULT_DURATION, MAX_TOASTS, dismissAllToasts, dismissToast, getToasts, subscribeToToasts, toast } from '@/lib/toast';
import { notificationLink, notificationToToast, showNotification, type Notification } from '@/lib/notifications';

afterEach(() => {
    dismissAllToasts();
});

function notification(overrides: Partial<Notification> = {}): Notification {
    return {
        id: 'abc',
        user_id: 'user-1',
        type: 'deployment_complete',
        title: 'MomentumAlpha is live',
        message: 'Deployment finished on IBKR.',
        data: { link: '/deployments/42' },
        read_at: null,
        created_at: '2026-11-30T18:00:00Z',
        ...overrides,
    };
}

describe('toast', () => {
    it('should add a toast and return its id', () => {
        const id = toast({ title: 'Saved' });

        expect(getToasts()).toHaveLength(1);
        expect(getToasts()[0]).toMatchObject({ id, title: 'Saved', tone: 'info' });
    });

    it('should use the tone shortcuts', () => {
        toast.success('Paused');
        toast.error('Failed', { message: 'No connection' });

        expect(getToasts().map((item) => item.tone)).toEqual(['success', 'error']);
        expect(getToasts()[1].message).toBe('No connection');
    });

    it('should keep errors on screen until closed, and close the rest on their own', () => {
        toast.success('Paused');
        toast.error('Failed');

        expect(getToasts()[0].duration).toBe(DEFAULT_DURATION.success);
        expect(getToasts()[1].duration).toBeNull();
    });

    it('should let the caller choose the duration, including keeping it up', () => {
        toast.info('Slow', { duration: 12_000 });
        toast.info('Sticky', { duration: null });

        expect(getToasts().map((item) => item.duration)).toEqual([12_000, null]);
    });

    it('should replace a toast shown again with the same id instead of adding another', () => {
        toast.info('Deploying…', { id: 'deploy' });
        toast.success('Deployed', { id: 'deploy' });

        expect(getToasts()).toHaveLength(1);
        expect(getToasts()[0]).toMatchObject({ title: 'Deployed', tone: 'success', version: 2 });
    });

    it('should keep its place in the stack when replaced', () => {
        toast.info('First', { id: 'a' });
        toast.info('Second', { id: 'b' });
        toast.info('First again', { id: 'a' });

        expect(getToasts().map((item) => item.title)).toEqual(['First again', 'Second']);
    });

    it(`should drop the oldest toast past ${MAX_TOASTS}`, () => {
        for (let i = 1; i <= MAX_TOASTS + 2; i++) {
            toast.info(`Toast ${i}`);
        }

        const titles = getToasts().map((item) => item.title);
        expect(titles).toHaveLength(MAX_TOASTS);
        expect(titles[0]).toBe('Toast 3');
        expect(titles[MAX_TOASTS - 1]).toBe(`Toast ${MAX_TOASTS + 2}`);
    });

    it('should close one toast by id and ignore unknown ids', () => {
        const keep = toast.info('Keep');
        const close = toast.info('Close');

        dismissToast(close);
        dismissToast('not-a-toast');

        expect(getToasts().map((item) => item.id)).toEqual([keep]);
    });

    it('should tell listeners about changes, and stop after unsubscribing', () => {
        const listener = vi.fn();
        const unsubscribe = subscribeToToasts(listener);

        const id = toast.info('Hello');
        dismissToast(id);
        expect(listener).toHaveBeenCalledTimes(2);

        unsubscribe();
        toast.info('Again');
        expect(listener).toHaveBeenCalledTimes(2);
    });

    it('should hand React a new array on every change', () => {
        const before = getToasts();
        toast.info('Hello');

        expect(getToasts()).not.toBe(before);
    });
});

describe('notifications', () => {
    it('should show a finished deployment as a success with a link to it', () => {
        expect(notificationToToast(notification())).toEqual({
            id: 'notification-abc',
            title: 'MomentumAlpha is live',
            message: 'Deployment finished on IBKR.',
            tone: 'success',
            action: { label: 'View deployment', href: '/deployments/42' },
        });
    });

    it('should show a shared strategy as info', () => {
        const options = notificationToToast(notification({ type: 'strategy_shared', data: { link: '/strategies/7' } }));

        expect(options.tone).toBe('info');
        expect(options.action).toEqual({ label: 'Open strategy', href: '/strategies/7' });
    });

    it('should still show a type the front end does not know yet', () => {
        const options = notificationToToast(notification({ type: 'risk_limit_hit' }));

        expect(options.tone).toBe('info');
        expect(options.action?.label).toBe('View');
    });

    it('should leave out the message and the button when there are none', () => {
        const options = notificationToToast(notification({ message: null, data: null }));

        expect(options.message).toBeUndefined();
        expect(options.action).toBeUndefined();
    });

    it('should only follow links inside the app', () => {
        expect(notificationLink(notification({ data: { link: '/deployments/42' } }))).toBe('/deployments/42');
        expect(notificationLink(notification({ data: { link: 'https://evil.example' } }))).toBeNull();
        expect(notificationLink(notification({ data: { link: '//evil.example' } }))).toBeNull();
        expect(notificationLink(notification({ data: { link: 42 } }))).toBeNull();
    });

    it('should show the same notification only once', () => {
        showNotification(notification());
        showNotification(notification());

        expect(getToasts()).toHaveLength(1);
    });
});
