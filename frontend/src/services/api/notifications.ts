/**
 * Notifications de la personne connectée (GET /notifications) : pop-up
 * « Ce RDV a été annulé par … » affiché jusqu'à « J'ai compris ».
 */
import type { NotificationAnnulation } from "@/types";
import { appeler } from "./client";
import { versNotification } from "./adaptateurs";
import type { NotificationJSON } from "./backendTypes";

/** Les notifications non lues, des plus anciennes aux plus récentes. */
export async function lister(): Promise<NotificationAnnulation[]> {
  return (await appeler<NotificationJSON[]>({ methode: "GET", chemin: "/notifications" })).map(versNotification);
}

/** « J'ai compris » : la notification ne s'affiche plus. */
export async function marquerLue(id: number): Promise<void> {
  await appeler<void>({ methode: "POST", chemin: `/notifications/${id}/lue` });
}
