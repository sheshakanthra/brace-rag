export type Catalogue = { [key: string]: string | Catalogue };
export function flatten(obj: Catalogue, prefix?: string): Record<string, unknown>;
export function compareCatalogues(catalogues: Record<string, Catalogue>): string[];
