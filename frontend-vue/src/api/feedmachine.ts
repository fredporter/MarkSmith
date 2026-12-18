/**
 * Feedmachine-owned dispatch + interests endpoints.
 *
 * MarkSmith is the host/consumer; Feedmachine registers these routes.
 * Legacy /api/dispatch and /api/profile/interests aliases remain only for
 * stored links/assets, never for new frontend calls.
 */
export const FEEDMACHINE_DISPATCH_API = '/api/feedmachine/dispatch'
export const FEEDMACHINE_INTERESTS_API = '/api/feedmachine/interests'

export const feedmachineDispatchPath = (path = ''): string =>
  path ? FEEDMACHINE_DISPATCH_API + '/' + path.replace(/^\//, '') : FEEDMACHINE_DISPATCH_API

export const feedmachineInterestsPath = (path = ''): string =>
  path ? FEEDMACHINE_INTERESTS_API + '/' + path.replace(/^\//, '') : FEEDMACHINE_INTERESTS_API

export const feedmachineBinderInterestsPath = (binderId: string): string =>
  '/api/feedmachine/binder/' + encodeURIComponent(binderId) + '/interests'
