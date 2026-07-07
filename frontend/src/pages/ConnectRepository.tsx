import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Github, Key, Loader2, User } from "lucide-react";
import { motion } from "framer-motion";
import { connectRepository, getErrorMessage } from "@/api/client";
import { useRepositoryContext } from "@/context/RepositoryContext";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function ConnectRepository() {
  const navigate = useNavigate();
  const { connect, isConnected } = useRepositoryContext();
  const [owner, setOwner] = useState("");
  const [repository, setRepository] = useState("");
  const [githubToken, setGithubToken] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (isConnected) {
      navigate("/", { replace: true });
    }
  }, [isConnected, navigate]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    const config = {
      owner: owner.trim(),
      repository: repository.trim(),
      github_token: githubToken.trim(),
    };

    try {
      const response = await connectRepository(config);
      if (response.success) {
        connect(config);
        navigate("/");
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-md"
      >
        <Card className="gradient-border">
          <CardHeader className="text-center">
            <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-cyan-400 to-violet-500">
              <Github className="h-7 w-7 text-slate-950" />
            </div>
            <CardTitle className="text-xl">Connect Repository</CardTitle>
            <CardDescription>
              Enter your GitHub credentials to start AI-powered code reviews. Tokens are stored
              only in your browser session.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium text-slate-300" htmlFor="owner">
                  GitHub Owner
                </label>
                <div className="relative">
                  <User className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
                  <Input
                    id="owner"
                    placeholder="microsoft"
                    value={owner}
                    onChange={(e) => setOwner(e.target.value)}
                    className="pl-9"
                    required
                    disabled={loading}
                  />
                </div>
              </div>

              <div className="space-y-2">
                <label className="text-sm font-medium text-slate-300" htmlFor="repository">
                  GitHub Repository
                </label>
                <div className="relative">
                  <Github className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
                  <Input
                    id="repository"
                    placeholder="vscode"
                    value={repository}
                    onChange={(e) => setRepository(e.target.value)}
                    className="pl-9"
                    required
                    disabled={loading}
                  />
                </div>
              </div>

              <div className="space-y-2">
                <label className="text-sm font-medium text-slate-300" htmlFor="token">
                  Personal Access Token
                </label>
                <div className="relative">
                  <Key className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
                  <Input
                    id="token"
                    type="password"
                    placeholder="github_pat_..."
                    value={githubToken}
                    onChange={(e) => setGithubToken(e.target.value)}
                    className="pl-9"
                    required
                    disabled={loading}
                    autoComplete="off"
                  />
                </div>
              </div>

              {error && (
                <p className="rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-300">
                  {error}
                </p>
              )}

              <Button type="submit" className="w-full" disabled={loading}>
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Validating access...
                  </>
                ) : (
                  "Connect Repository"
                )}
              </Button>
            </form>
          </CardContent>
        </Card>
      </motion.div>
    </div>
  );
}
