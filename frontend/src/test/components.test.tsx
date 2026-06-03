import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { StatCard } from '@/components/ui/StatCard';
import { EmptyState } from '@/components/ui/PageLoader';
import { Users } from 'lucide-react';

describe('StatusBadge', () => {
  it('renders present status with correct styling', () => {
    const { container } = render(<StatusBadge status="present" />);
    expect(container.textContent).toBe('Present');
  });

  it('renders absent status', () => {
    const { container } = render(<StatusBadge status="absent" />);
    expect(container.textContent).toBe('Absent');
  });

  it('renders late status', () => {
    const { container } = render(<StatusBadge status="late" />);
    expect(container.textContent).toBe('Late');
  });

  it('renders online status', () => {
    const { container } = render(<StatusBadge status="online" />);
    expect(container.textContent).toBe('Online');
  });

  it('renders custom status gracefully', () => {
    const { container } = render(<StatusBadge status="custom_status" />);
    expect(container.textContent).toBe('custom_status');
  });
});

describe('StatCard', () => {
  it('renders title and value', () => {
    render(
      <StatCard
        title="Total Users"
        value={42}
        icon={<Users data-testid="icon" />}
      />
    );
    expect(screen.getByText('Total Users')).toBeInTheDocument();
    expect(screen.getByText('42')).toBeInTheDocument();
  });

  it('renders change indicator when provided', () => {
    render(
      <StatCard
        title="Present"
        value={85}
        change="+5.2%"
        changeType="positive"
        icon={<Users />}
      />
    );
    expect(screen.getByText('+5.2%')).toBeInTheDocument();
  });
});

describe('EmptyState', () => {
  it('renders title and description', () => {
    render(
      <EmptyState
        icon={<Users />}
        title="No data found"
        description="There are no records to display"
      />
    );
    expect(screen.getByText('No data found')).toBeInTheDocument();
    expect(screen.getByText('There are no records to display')).toBeInTheDocument();
  });

  it('renders action button when provided', () => {
    render(
      <EmptyState
        icon={<Users />}
        title="Empty"
        description="Nothing here"
        action={<button>Add Item</button>}
      />
    );
    expect(screen.getByText('Add Item')).toBeInTheDocument();
  });
});
