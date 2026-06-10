import type { Variants } from "framer-motion";

// Page transition — wrap every page component's root div
export const pageVariants: Variants = {
  initial: { opacity: 0, y: 20 },
  animate: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.3, ease: [0.25, 0.46, 0.45, 0.94] },
  },
  exit: {
    opacity: 0,
    y: -20,
    transition: { duration: 0.2, ease: "easeIn" },
  },
};

// Card entrance — single card sliding in
export const cardVariants: Variants = {
  initial: { opacity: 0, x: -20, scale: 0.97 },
  animate: {
    opacity: 1,
    x: 0,
    scale: 1,
    transition: { duration: 0.28, ease: [0.25, 0.46, 0.45, 0.94] },
  },
  exit: {
    opacity: 0,
    x: 20,
    scale: 0.97,
    transition: { duration: 0.2, ease: "easeIn" },
  },
};

// List container — staggers children
export const listContainerVariants: Variants = {
  initial: {},
  animate: {
    transition: { staggerChildren: 0.06, delayChildren: 0.05 },
  },
};

// List item — used as child of listContainerVariants
export const listItemVariants: Variants = {
  initial: { opacity: 0, y: 12 },
  animate: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.25, ease: "easeOut" },
  },
  exit: {
    opacity: 0,
    y: -8,
    transition: { duration: 0.15 },
  },
};

// Stat card — for the 4 summary stats at top of dashboard
export const statCardVariants: Variants = {
  initial: { opacity: 0, scale: 0.93 },
  animate: {
    opacity: 1,
    scale: 1,
    transition: { duration: 0.35, ease: [0.34, 1.56, 0.64, 1] }, // spring-like
  },
};

// Status change pulse — triggers when status changes on an existing card
export const statusChangedVariants: Variants = {
  idle: { scale: 1 },
  changed: {
    scale: [1, 1.05, 0.98, 1.02, 1],
    transition: { duration: 0.4, ease: "easeInOut" },
  },
};

// Failed shake — triggers when deployment fails
export const failedShakeVariants: Variants = {
  idle: { x: 0 },
  shake: {
    x: [0, -6, 6, -5, 5, -3, 3, 0],
    transition: { duration: 0.5, ease: "easeInOut" },
  },
};

// Success flash — card border flashes green on success
export const successFlashVariants: Variants = {
  idle: { boxShadow: "0 0 0 1px #2a2f45" },
  flash: {
    boxShadow: [
      "0 0 0 1px #2a2f45",
      "0 0 0 2px #34c77b",
      "0 0 0 3px #34c77b80",
      "0 0 0 1px #34c77b40",
      "0 0 0 1px #34c77b20",
    ],
    transition: { duration: 1.2, ease: "easeOut" },
  },
};

// Toast enter/exit
export const toastVariants: Variants = {
  initial: { opacity: 0, x: 60, scale: 0.95 },
  animate: {
    opacity: 1,
    x: 0,
    scale: 1,
    transition: { duration: 0.3, ease: [0.34, 1.56, 0.64, 1] },
  },
  exit: {
    opacity: 0,
    x: 60,
    scale: 0.95,
    transition: { duration: 0.2, ease: "easeIn" },
  },
};

// Accordion expand (for history row detail)
export const accordionVariants: Variants = {
  collapsed: { height: 0, opacity: 0 },
  expanded: {
    height: "auto",
    opacity: 1,
    transition: { duration: 0.3, ease: [0.25, 0.46, 0.45, 0.94] },
  },
};

// Pulse for running/unknown status indicators
export const pulseVariants: Variants = {
  pulse: {
    scale: [1, 1.3, 1],
    opacity: [1, 0.6, 1],
    transition: { duration: 2, repeat: Infinity, ease: "easeInOut" },
  },
};
