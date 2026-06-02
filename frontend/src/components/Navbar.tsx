"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { isAuthenticated, getUser, clearAuth } from "@/lib/auth";
import styles from "./Navbar.module.css";

export default function Navbar() {
  const pathname = usePathname();
  const [loggedIn, setLoggedIn] = useState(false);
  const [userName, setUserName] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    setLoggedIn(isAuthenticated());
    const user = getUser();
    if (user) setUserName(user.full_name);
  }, [pathname]);

  const handleLogout = () => {
    clearAuth();
    setLoggedIn(false);
    window.location.href = "/";
  };

  const navLinks = loggedIn
    ? [
        { href: "/dashboard", label: "Dashboard" },
        { href: "/score", label: "Score" },
        { href: "/rewrite", label: "Rewrite" },
      ]
    : [];

  return (
    <nav className={styles.navbar}>
      <div className={styles.container}>
        <Link href="/" className={styles.logo}>
          <span className={styles.logoIcon}>⚡</span>
          <span className={styles.logoText}>Apply<span className={styles.logoAccent}>Pro</span></span>
        </Link>

        <div className={`${styles.navLinks} ${menuOpen ? styles.open : ""}`}>
          {navLinks.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className={`${styles.navLink} ${pathname === link.href ? styles.active : ""}`}
              onClick={() => setMenuOpen(false)}
            >
              {link.label}
            </Link>
          ))}
        </div>

        <div className={styles.navActions}>
          {loggedIn ? (
            <div className={styles.userMenu}>
              <span className={styles.userName}>{userName}</span>
              <button onClick={handleLogout} className={styles.logoutBtn}>
                Logout
              </button>
            </div>
          ) : (
            <div className={styles.authButtons}>
              <Link href="/login" className="btn btn-ghost">Login</Link>
              <Link href="/register" className="btn btn-primary">Get Started</Link>
            </div>
          )}

          <button
            className={styles.menuToggle}
            onClick={() => setMenuOpen(!menuOpen)}
            aria-label="Toggle menu"
          >
            <span className={`${styles.menuBar} ${menuOpen ? styles.menuOpen : ""}`} />
          </button>
        </div>
      </div>
    </nav>
  );
}
