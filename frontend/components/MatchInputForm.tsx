// CricSim Frontend - Match Input Form Component

"use client";

import { useForm } from "react-hook-form";
import type { MatchState } from "@/types";

interface Props {
  onSubmit: (data: MatchState) => void;
  isLoading: boolean;
  availableVenues?: string[];
  availableTeams?: string[];
}

function Field({
  label,
  id,
  min,
  max,
  placeholder,
  error,
  register,
}: {
  label: string;
  id: keyof MatchState;
  min: number;
  max: number;
  placeholder: string;
  error?: string;
  register: ReturnType<typeof useForm<MatchState>>["register"];
}) {
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="text-sm font-semibold text-slate-300 tracking-wide uppercase">
        {label}
      </label>
      <input
        id={id}
        type="number"
        min={min}
        max={max}
        placeholder={placeholder}
        className={`input-field ${error ? "border-red-500 focus:ring-red-500" : ""}`}
        {...register(id, { valueAsNumber: true })}
      />
      {error && <p className="text-xs text-red-400 mt-0.5">{error}</p>}
    </div>
  );
}

export function MatchInputForm({ onSubmit, isLoading, availableVenues = [], availableTeams = [] }: Props) {
  const {
    register,
    handleSubmit,
    formState: { errors },
    watch,
  } = useForm<MatchState>({
    defaultValues: {
      target_runs: 180,
      current_runs: 138,
      balls_left: 24,
      wickets_down: 4,
    },
  });

  const values = watch();

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
        <Field
          label="Target Runs"
          id="target_runs"
          min={1}
          max={500}
          placeholder="e.g. 180"
          error={errors.target_runs?.message}
          register={register as ReturnType<typeof useForm<MatchState>>["register"]}
        />
        <Field
          label="Current Score"
          id="current_runs"
          min={0}
          max={499}
          placeholder="e.g. 138"
          error={errors.current_runs?.message}
          register={register as ReturnType<typeof useForm<MatchState>>["register"]}
        />
        <Field
          label="Balls Remaining"
          id="balls_left"
          min={0}
          max={120}
          placeholder="e.g. 24"
          error={errors.balls_left?.message}
          register={register as ReturnType<typeof useForm<MatchState>>["register"]}
        />
        <Field
          label="Wickets Down"
          id="wickets_down"
          min={0}
          max={9}
          placeholder="e.g. 4"
          error={errors.wickets_down?.message}
          register={register as ReturnType<typeof useForm<MatchState>>["register"]}
        />
        <div className="flex flex-col gap-1.5 sm:col-span-2 md:col-span-1">
          <label htmlFor="venue" className="text-sm font-semibold text-slate-300 tracking-wide uppercase">
            Venue (Optional)
          </label>
          <select
            id="venue"
            className="input-field cursor-pointer"
            {...register("venue")}
          >
            <option value="">-- Global Average (All Venues) --</option>
            {availableVenues.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </div>
        <div className="flex flex-col gap-1.5 sm:col-span-2 md:col-span-1">
          <label htmlFor="batting_team" className="text-sm font-semibold text-slate-300 tracking-wide uppercase">
            Batting Team (Optional)
          </label>
          <select
            id="batting_team"
            className="input-field cursor-pointer"
            {...register("batting_team")}
          >
            <option value="">-- Global Average (All Teams) --</option>
            {availableTeams.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Live summary */}
      <div className="flex items-center justify-between text-xs text-slate-400 px-1">
        <span>Need {Math.max(0, (values.target_runs || 0) - (values.current_runs || 0))} runs</span>
        <span>
          RRR:{" "}
          {values.balls_left
            ? (
                ((Math.max(0, (values.target_runs || 0) - (values.current_runs || 0)) * 6) /
                  values.balls_left)
              ).toFixed(2)
            : "—"}
        </span>
        <span>{10 - (values.wickets_down || 0)} wickets in hand</span>
      </div>

      <button
        id="simulate-btn"
        type="submit"
        disabled={isLoading}
        className="btn-primary w-full"
      >
        {isLoading ? (
          <span className="flex items-center justify-center gap-2">
            <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
            </svg>
            Simulating 10,000 matches…
          </span>
        ) : (
          "⚡ Run Simulation"
        )}
      </button>
    </form>
  );
}
