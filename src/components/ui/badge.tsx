import * as React from "react";
import { cn } from "@/lib/utils";

function Badge({ className, ...props }: React.HTMLAttributes<HTMLSpanElement>) {
  return (
    <span
      className={cn(
        "inline-flex h-5 max-w-full items-center gap-1 whitespace-nowrap rounded-sm border bg-transparent px-1.5 text-xs font-medium",
        className,
      )}
      {...props}
    />
  );
}

export { Badge };
