"use client";

import * as React from "react";
import * as TogglePrimitive from "@radix-ui/react-toggle";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const toggleVariants = cva(
  "inline-flex items-center justify-center rounded-md border border-[#2C3340] bg-transparent text-xs font-medium text-[#EDE8DF] hover:bg-[#DE8C4A]/10 active:bg-[#DE8C4A]/16 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#DE8C4A] focus-visible:ring-offset-2 focus-visible:ring-offset-[#0A0C0F] disabled:pointer-events-none disabled:opacity-50 data-[state=on]:border-[#DE8C4A] data-[state=on]:bg-[#DE8C4A] data-[state=on]:text-[#0A0C0F]",
);

const Toggle = React.forwardRef<
  React.ElementRef<typeof TogglePrimitive.Root>,
  React.ComponentPropsWithoutRef<typeof TogglePrimitive.Root> & VariantProps<typeof toggleVariants>
>(({ className, ...props }, ref) => (
  <TogglePrimitive.Root ref={ref} className={cn(toggleVariants(), className)} {...props} />
));
Toggle.displayName = TogglePrimitive.Root.displayName;

export { Toggle, toggleVariants };
