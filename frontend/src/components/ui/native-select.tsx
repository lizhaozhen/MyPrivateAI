import type { ComponentProps } from 'react'
import { cn } from '@/lib/utils'

/** A plain <select> styled like the shadcn inputs; it keeps native form and keyboard behaviour. */
export function NativeSelect({ className, ...props }: ComponentProps<'select'>) {
  return <select data-slot="native-select" className={cn(
    'h-9 rounded-md border border-input bg-transparent px-3 text-sm text-foreground shadow-xs transition-[color,box-shadow]',
    'focus-visible:border-ring focus-visible:outline-none focus-visible:ring-[3px] focus-visible:ring-ring/50 disabled:cursor-not-allowed disabled:opacity-50',
    className)} {...props} />
}
