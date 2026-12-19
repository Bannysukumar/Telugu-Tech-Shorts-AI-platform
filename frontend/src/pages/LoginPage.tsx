import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff } from "lucide-react";
import { Navigate, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { useAuth } from "../context/AuthContext";
import { Button, Card, Input } from "../components/ui";
import { errorMessage } from "../services/api";

const schema = z.object({
  email: z.string().email(),
  password: z.string().min(8),
  remember: z.boolean(),
});

type FormValues = z.infer<typeof schema>;

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [show, setShow] = useState(false);
  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { email: "", password: "", remember: true },
  });

  if (user) return <Navigate to="/" replace />;

  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <Card className="w-full max-w-md border-accent-blue/20">
        <p className="text-sm text-accent-blue">ChillByte Telugu</p>
        <h1 className="font-display mt-2 text-3xl font-semibold">Studio login</h1>
        <p className="mt-2 text-sm text-ink-400">Manage auto Shorts — generation, schedule, and YouTube publish.</p>
        <form
          className="mt-6 space-y-4"
          onSubmit={form.handleSubmit(async (values) => {
            try {
              await login(values.email, values.password, values.remember);
              toast.success("Welcome back");
              navigate("/");
            } catch (error) {
              toast.error(errorMessage(error));
            }
          })}
        >
          <label className="block text-sm text-ink-300">
            Email
            <Input className="mt-1.5" type="email" autoComplete="username" {...form.register("email")} />
          </label>
          <label className="block text-sm text-ink-300">
            Password
            <div className="relative mt-1.5">
              <Input type={show ? "text" : "password"} autoComplete="current-password" {...form.register("password")} />
              <button type="button" className="absolute right-3 top-2.5 text-ink-400" onClick={() => setShow((v) => !v)} aria-label="Toggle password visibility">
                {show ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </label>
          <label className="flex items-center gap-2 text-sm text-ink-300">
            <input type="checkbox" className="accent-accent-blue" {...form.register("remember")} />
            Keep me signed in
          </label>
          <Button className="w-full" type="submit" disabled={form.formState.isSubmitting}>
            {form.formState.isSubmitting ? "Signing in…" : "Sign in"}
          </Button>
        </form>
      </Card>
    </div>
  );
}
