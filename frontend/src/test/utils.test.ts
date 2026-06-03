import { describe, it, expect } from 'vitest';
import {
  formatDate, formatTime, formatDateTime, getRelativeTime,
  getInitials, getStatusColor, formatConfidence, formatPercentage,
  cn, debounce,
} from '@/utils';

describe('formatDate', () => {
  it('formats a date string', () => {
    const result = formatDate('2024-06-15T10:30:00Z');
    expect(result).toContain('Jun');
    expect(result).toContain('15');
    expect(result).toContain('2024');
  });
});

describe('formatTime', () => {
  it('formats time from ISO string', () => {
    const result = formatTime('2024-06-15T14:30:00Z');
    expect(result).toMatch(/\d{2}:\d{2}/);
  });
});

describe('getInitials', () => {
  it('returns initials from full name', () => {
    expect(getInitials('John Doe')).toBe('JD');
  });

  it('returns single initial for single name', () => {
    expect(getInitials('Alice')).toBe('A');
  });

  it('limits to 2 characters', () => {
    expect(getInitials('John Michael Doe')).toBe('JM');
  });
});

describe('getStatusColor', () => {
  it('returns success for present', () => {
    expect(getStatusColor('present')).toBe('success');
  });

  it('returns danger for absent', () => {
    expect(getStatusColor('absent')).toBe('danger');
  });

  it('returns warning for late', () => {
    expect(getStatusColor('late')).toBe('warning');
  });

  it('returns info for unknown statuses', () => {
    expect(getStatusColor('something_else')).toBe('info');
  });
});

describe('formatConfidence', () => {
  it('formats confidence as percentage', () => {
    expect(formatConfidence(0.95)).toBe('95.0%');
  });

  it('formats low confidence', () => {
    expect(formatConfidence(0.5)).toBe('50.0%');
  });
});

describe('formatPercentage', () => {
  it('formats decimal as percentage', () => {
    expect(formatPercentage(0.85)).toBe('85.0%');
  });
});

describe('cn', () => {
  it('merges class names', () => {
    const result = cn('text-red-500', 'bg-blue-500');
    expect(result).toContain('text-red-500');
    expect(result).toContain('bg-blue-500');
  });

  it('handles conditional classes', () => {
    const result = cn('base', false && 'hidden', 'visible');
    expect(result).toContain('base');
    expect(result).toContain('visible');
    expect(result).not.toContain('hidden');
  });
});

describe('getRelativeTime', () => {
  it('returns "Just now" for recent dates', () => {
    expect(getRelativeTime(new Date())).toBe('Just now');
  });

  it('returns minutes ago for recent times', () => {
    const fiveMinAgo = new Date(Date.now() - 5 * 60 * 1000);
    expect(getRelativeTime(fiveMinAgo)).toBe('5m ago');
  });

  it('returns hours ago', () => {
    const twoHoursAgo = new Date(Date.now() - 2 * 60 * 60 * 1000);
    expect(getRelativeTime(twoHoursAgo)).toBe('2h ago');
  });
});
