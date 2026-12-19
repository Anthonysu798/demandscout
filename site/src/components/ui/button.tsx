import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

export const buttonVariants = cva(
  "group/btn relative inline-flex select-none items-center justify-center gap-2 whitespace-nowrap rounded-[10px] text-[15px] font-bold tracking-[-0.01em] transition-[background-color,color,box-shadow,transform] duration-200 ease-out active:scale-[0.97] disabled:pointer-events-none disabled:opacity-50 [&_svg]:size-4 [&_svg]:shrink-0",
  {
    variants: {
      variant: {
        primary: "bg-ink text-white shadow-btn hover:bg-[#1e2420]",
        secondary: "bg-card text-ink shadow-card hover:bg-sunk",
        ghost: "text-ink-2 hover:bg-sunk hover:text-ink",
        signal: "bg-signal text-ink hover:bg-[#ff6e50] shadow-[0_0_0_1px_rgb(12_15_13/.12),0_2px_6px_-1px_rgb(196_57_26/.4)]",
      },
      size: {
        sm: "h-8 px-3 text-[13px] rounded-[8px]",
        md: "h-10 px-4",
        lg: "h-12 px-5 text-base rounded-[12px]",
        icon: "size-9 rounded-[8px]",
      },
    },
    defaultVariants: { variant: "primary", size: "md" },
  },
);

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement>, VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}
export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(({ className, variant, size, asChild, ...props }, ref) => {
  const Comp = asChild ? Slot : "button";
  return <Comp ref={ref} className={cn(buttonVariants({ variant, size }), className)} {...props} />;
});
Button.displayName = "Button";
