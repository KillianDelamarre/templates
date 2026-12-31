import { storage } from 'wxt/utils/storage'

/** Kept by the browser, and shared by the popup and every open page. */
export const enabled = storage.defineItem<boolean>('sync:enabled', { fallback: true })
