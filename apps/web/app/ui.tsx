"use client";
import { Slot } from "@radix-ui/react-slot";
import * as Dialog from "@radix-ui/react-dialog";
import { cva } from "class-variance-authority";
import { X, LoaderCircle, AlertCircle, CheckCircle2 } from "lucide-react";

const button = cva("btn", {
  variants: { variant: { primary: "solid", outline: "outlineBtn" } },
  defaultVariants: { variant: "primary" },
});
export function Button({
  asChild,
  variant,
  className,
  ...props
}: React.ComponentProps<"button"> & {
  asChild?: boolean;
  variant?: "primary" | "outline";
}) {
  const Component = asChild ? Slot : "button";
  return (
    <Component
      data-slot="button"
      className={button({ variant, className })}
      {...props}
    />
  );
}
export function Help() {
  return (
    <Dialog.Root>
      <Dialog.Trigger>Languages</Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-slate-950/40 z-20" />
        <Dialog.Content className="panel fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 z-30 w-[min(420px,92vw)]">
          <Dialog.Title className="font-bold text-xl">
            Your language
          </Dialog.Title>
          <Dialog.Description className="mt-4">
            Choose English, हिन्दी or Hinglish for explanations. You can write
            Hindi in Devanagari or Roman letters. The technical term question
            stays in English.
          </Dialog.Description>
          <Dialog.Close aria-label="Close" className="absolute top-6 right-6">
            <X />
          </Dialog.Close>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function Feedback({
  state,
  children,
}: {
  state: "loading" | "error" | "empty" | "success";
  children: React.ReactNode;
}) {
  const Icon = {
    loading: LoaderCircle,
    error: AlertCircle,
    empty: null,
    success: CheckCircle2,
  }[state];
  return (
    <div
      role={state === "error" ? "alert" : "status"}
      className={"notice " + state}
    >
      {Icon && (
        <Icon
          size={19}
          className={state === "loading" ? "motion-safe:animate-spin" : ""}
        />
      )}
      <div>{children}</div>
    </div>
  );
}
export function Citation({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <details>
      <summary>SourceTrace · {title}</summary>
      <blockquote className="mt-2 whitespace-pre-wrap">{children}</blockquote>
    </details>
  );
}
export function PanelSkeleton({
  label,
  rows = 3,
}: {
  label: string;
  rows?: number;
}) {
  return (
    <div className="panel skeletonCard" role="status" aria-busy="true">
      <div className="skeletonMeta">
        <LoaderCircle size={17} className="motion-safe:animate-spin" aria-hidden />
        <span>{label}</span>
      </div>
      <div className="skeletonLine is-short" aria-hidden />
      <div className="skeletonLine is-title" aria-hidden />
      <div className="skeletonBlock" aria-hidden />
      {Array.from({ length: rows }, (_, i) => (
        <div
          key={i}
          className={
            i === rows - 1 ? "skeletonLine is-medium" : "skeletonLine"
          }
          aria-hidden
        />
      ))}
    </div>
  );
}
