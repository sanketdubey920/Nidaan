import React from "react";

export const NidaanLogo: React.FC<{
  size?: number;
  showText?: boolean;
  dark?: boolean;
}> = ({ size = 44, dark = false }) => (
  <div
    className={`inline-flex items-center ${
      dark ? "rounded-lg bg-white/95 px-2 py-1 shadow-xs" : ""
    }`}
  >
    <img
      src="/nidaan-logo.png"
      alt="NIDAAN — Grievance Intelligence Platform"
      style={{ height: `${size}px`, width: "auto" }}
      className="object-contain"
    />
  </div>
);
