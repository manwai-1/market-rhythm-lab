"use client";

import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-md text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#DE8C4A] focus-visible:ring-offset-2 focus-visible:ring-offset-[#0A0C0F] disabled:pointer-events-none disabled:opacity-50 [&_svg]:pointer-events-none [&_svg]:shrink-0",
  {
    variants: {
      variant: {
        default: "bg-[#DE8C4A] text-[#0A0C0F]",
        outline:
          "border border-[#2C3340] bg-[#0A0C0F] text-[#EDE8DF] hover:bg-[#DE8C4A]/10 active:bg-[#DE8C4A]/16",
        ghost: "bg-transparent text-[#EDE8DF] hover:bg-[#DE8C4A]/10 active:bg-[#DE8C4A]/16",
      },
      size: {
        default: "h-9 px-[14px]",
        icon: "h-11 w-11",
        cell: "h-auto w-full whitespace-normal rounded-sm px-2 py-1.5 text-left font-normal",
      },
    },
    defaultVariants: {
      variant: "outline",
      size: "default",
    },
  },
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, type = "button", ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        {...(asChild ? {} : { type })}
        {...props}
      />
    );
  },
);
Button.displayName = "Button";

export { Button, buttonVariants };
