import { useLocation } from "react-router-dom";
import { Menu } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { Sidebar } from "./Sidebar";

interface MobileNavProps {
  onNavigate: (path: string, hash?: string) => void;
}

export function MobileNav({ onNavigate }: MobileNavProps) {
  const location = useLocation();

  return (
    <Sheet>
      <SheetTrigger asChild>
        <Button variant="ghost" size="icon" className="lg:hidden">
          <Menu className="h-5 w-5" />
        </Button>
      </SheetTrigger>
      <SheetContent side="left" className="p-0">
        <Sidebar
          activePath={location.pathname}
          onNavigate={onNavigate}
          className="w-full border-0"
        />
      </SheetContent>
    </Sheet>
  );
}
