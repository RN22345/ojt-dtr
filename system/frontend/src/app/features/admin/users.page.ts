// Admin users page (FR-ADM-01): list with search and role filter, create, change, deactivate or activate, reset password.
// The form is inline. Its values stay when the app is offline or a save fails (TC-ST-ADM-02).
// FR-ADM-05: import accounts from a CSV file. The page shows the checked rows first, then creates the
// correct rows one at a time with the same server action as the "New user" form.
import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { AlertController, IonBadge, IonButton, IonInput, IonNote, IonSelect, IonSelectOption } from '@ionic/angular';
import { AdminApi } from '../../data/admin/admin-api.service';
import { AdminRole, AdminUser } from '../../data/admin/admin-models';
import { STRINGS } from '../../shared/strings';
import { ADM_STRINGS } from '../../shared/strings-adm';
import {
  EMPTY_USER,
  UserForm,
  errorMessage,
  filterUsers,
  hasErrors,
  validatePassword,
  validateUser,
} from './admin-forms';
import { AdminOnline } from './admin-online.service';
import { AdminPageComponent } from './admin-page.component';
import { ImportRow, parseUserImport } from './user-import';

type Mode = 'create' | 'edit' | 'password' | 'import' | null;

type ImportResult = 'ready' | 'invalid' | 'created' | 'failed' | 'not-sent';

interface ImportView extends ImportRow {
  result: ImportResult;
  reason: string;
}

@Component({
  selector: 'app-admin-users-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [AdminPageComponent, IonButton, IonInput, IonNote, IonSelect, IonSelectOption, IonBadge],
  template: `
    <app-admin-page [title]="pages.adminUsers" [error]="error()" [notice]="notice()">
      <div class="adm-bar">
        <ion-input [label]="t.search" labelPlacement="stacked" fill="outline" [value]="search()"
          (ionInput)="search.set($any($event).detail.value ?? '')" data-testid="search" />
        <ion-select [label]="t.filterRole" labelPlacement="stacked" fill="outline" interface="popover"
          [value]="roleFilter()" (ionChange)="roleFilter.set($any($event).detail.value ?? '')" data-testid="role-filter">
          <ion-select-option value="">{{ s.all }}</ion-select-option>
          @for (r of roles; track r) {
            <ion-select-option [value]="r">{{ s.roles[r] }}</ion-select-option>
          }
        </ion-select>
        <ion-button (click)="open('create')" data-testid="new">{{ t.create }}</ion-button>
        <ion-button fill="outline" (click)="open('import')" data-testid="import">{{ imp.open }}</ion-button>
      </div>

      @if (mode() === 'import') {
        <section class="adm-form" data-testid="import-form">
          <h2>{{ imp.title }}</h2>
          <p class="adm-muted adm-wide">{{ imp.help }}</p>
          <label class="adm-wide">
            {{ imp.file }}
            <input type="file" accept=".csv,text/csv" [disabled]="busy()" (change)="pickFile($event)" data-testid="import-file" />
          </label>
          @if (importRows().length > 0) {
            <p class="adm-wide" data-testid="import-summary">{{ imp.summary(readyCount(), invalidCount()) }}</p>
            <div class="adm-scroll adm-wide" tabindex="0">
              <table class="adm-table" data-testid="import-table">
                <thead>
                  <tr>
                    <th>{{ imp.line }}</th>
                    <th>{{ t.email }}</th>
                    <th>{{ t.fullName }}</th>
                    <th>{{ t.role }}</th>
                    <th>{{ imp.result }}</th>
                  </tr>
                </thead>
                <tbody>
                  @for (r of importRows(); track r.line) {
                    <tr>
                      <td>{{ r.line }}</td>
                      <td>{{ r.form.email }}</td>
                      <td>{{ r.form.fullName }}</td>
                      <td>{{ r.form.role ? s.roles[r.form.role] : '-' }}</td>
                      <td>
                        @if (r.result === 'invalid') {
                          @for (e of r.errors; track e) {
                            <ion-note color="danger" class="adm-block">{{ e }}</ion-note>
                          }
                        } @else {
                          <ion-note [color]="resultColor(r.result)">{{ resultText(r) }}</ion-note>
                        }
                      </td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          }
          <div class="adm-actions adm-wide">
            <ion-button [disabled]="!canSave() || readyCount() === 0" (click)="runImport()" data-testid="import-start">
              {{ busy() ? s.saving : imp.start(readyCount()) }}
            </ion-button>
            <ion-button fill="outline" [disabled]="busy()" (click)="close()">{{ s.cancel }}</ion-button>
          </div>
        </section>
      }

      @if (mode() === 'create' || mode() === 'edit') {
        <form class="adm-form" (submit)="$event.preventDefault(); save()" novalidate data-testid="form">
          <h2>{{ mode() === 'create' ? t.createTitle : t.editTitle }}</h2>
          @if (mode() === 'create') {
            <div>
              <ion-input type="email" autocomplete="off" [label]="t.email" labelPlacement="stacked" fill="outline"
                [value]="form().email" (ionInput)="patch({ email: $any($event).detail.value ?? '' })" data-testid="email" />
              @if (shown().email; as m) {
                <ion-note color="danger">{{ m }}</ion-note>
              }
            </div>
            <div>
              <ion-input type="password" autocomplete="new-password" [label]="t.password" labelPlacement="stacked" fill="outline"
                [value]="form().password" (ionInput)="patch({ password: $any($event).detail.value ?? '' })" data-testid="password" />
              @if (shown().password; as m) {
                <ion-note color="danger">{{ m }}</ion-note>
              }
            </div>
          } @else {
            <p class="adm-muted adm-wide">{{ t.emailNote }}</p>
          }
          <div>
            <ion-input [label]="t.fullName" labelPlacement="stacked" fill="outline"
              [value]="form().fullName" (ionInput)="patch({ fullName: $any($event).detail.value ?? '' })" data-testid="full-name" />
            @if (shown().fullName; as m) {
              <ion-note color="danger">{{ m }}</ion-note>
            }
          </div>
          <div>
            <ion-input inputmode="tel" [label]="t.contact" labelPlacement="stacked" fill="outline"
              [value]="form().contactNo" (ionInput)="patch({ contactNo: $any($event).detail.value ?? '' })" data-testid="contact" />
            @if (shown().contactNo; as m) {
              <ion-note color="danger">{{ m }}</ion-note>
            }
          </div>
          <div>
            <ion-select [label]="t.role" labelPlacement="stacked" fill="outline" interface="popover"
              [value]="form().role" (ionChange)="patch({ role: $any($event).detail.value ?? '' })" data-testid="role">
              @for (r of roles; track r) {
                <ion-select-option [value]="r">{{ s.roles[r] }}</ion-select-option>
              }
            </ion-select>
            @if (shown().role; as m) {
              <ion-note color="danger">{{ m }}</ion-note>
            }
          </div>
          <div class="adm-actions adm-wide">
            <ion-button type="submit" [disabled]="!canSave()" data-testid="save">{{ busy() ? s.saving : s.save }}</ion-button>
            <ion-button fill="outline" (click)="close()">{{ s.cancel }}</ion-button>
          </div>
        </form>
      }

      @if (mode() === 'password') {
        <form class="adm-form" (submit)="$event.preventDefault(); savePassword()" novalidate data-testid="password-form">
          <h2>{{ t.resetPassword }}: {{ target()?.fullName }}</h2>
          <div>
            <ion-input type="password" autocomplete="new-password" [label]="t.newPassword" labelPlacement="stacked" fill="outline"
              [value]="newPassword()" (ionInput)="newPassword.set($any($event).detail.value ?? '')" data-testid="new-password" />
            @if (submitted() && passwordError(); as m) {
              <ion-note color="danger">{{ m }}</ion-note>
            }
          </div>
          <div class="adm-actions adm-wide">
            <ion-button type="submit" [disabled]="!canSave()" data-testid="save-password">{{ busy() ? s.saving : s.save }}</ion-button>
            <ion-button fill="outline" (click)="close()">{{ s.cancel }}</ion-button>
          </div>
        </form>
      }

      <div class="adm-scroll" tabindex="0">
        <table class="adm-table" data-testid="table">
          <thead>
            <tr>
              <th>{{ t.tableName }}</th>
              <th>{{ t.tableRole }}</th>
              <th>{{ t.tableContact }}</th>
              <th>{{ t.tableStatus }}</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            @for (u of visible(); track u.id) {
              <tr>
                <td>{{ u.fullName }}</td>
                <td>{{ s.roles[u.role] }}</td>
                <td>{{ u.contactNo || '-' }}</td>
                <td>
                  <ion-badge [color]="u.status === 'active' ? 'success' : 'medium'">
                    {{ u.status === 'active' ? s.statusActive : s.statusInactive }}
                  </ion-badge>
                </td>
                <td class="adm-actions">
                  <ion-button size="small" fill="outline" (click)="open('edit', u)">{{ s.edit }}</ion-button>
                  <ion-button size="small" fill="outline" (click)="open('password', u)">{{ t.resetPassword }}</ion-button>
                  <ion-button size="small" fill="outline" [color]="u.status === 'active' ? 'danger' : 'success'"
                    [disabled]="!canSave()" (click)="toggleActive(u)">
                    {{ u.status === 'active' ? t.deactivate : t.activate }}
                  </ion-button>
                </td>
              </tr>
            }
          </tbody>
        </table>
      </div>
      @if (!loading() && visible().length === 0) {
        <p class="adm-muted">{{ s.empty }}</p>
      }
    </app-admin-page>
  `,
})
export class AdminUsersPage implements OnInit {
  private readonly api = inject(AdminApi);
  private readonly online = inject(AdminOnline);
  private readonly alerts = inject(AlertController);
  protected readonly pages = STRINGS.pages;
  protected readonly s = ADM_STRINGS;
  protected readonly t = ADM_STRINGS.users;
  protected readonly imp = ADM_STRINGS.importUsers;
  protected readonly roles: AdminRole[] = ['ojt', 'facilitator', 'admin'];

  protected readonly users = signal<AdminUser[]>([]);
  protected readonly loading = signal(false);
  protected readonly busy = signal(false);
  protected readonly error = signal('');
  protected readonly notice = signal('');
  protected readonly search = signal('');
  protected readonly roleFilter = signal<AdminRole | ''>('');

  protected readonly mode = signal<Mode>(null);
  protected readonly target = signal<AdminUser | null>(null);
  protected readonly form = signal<UserForm>(EMPTY_USER);
  protected readonly newPassword = signal('');
  protected readonly submitted = signal(false);
  /** FR-ADM-05: the rows of the selected CSV file and the result of each row. */
  protected readonly importRows = signal<ImportView[]>([]);
  protected readonly readyCount = computed(() => this.importRows().filter((r) => r.result === 'ready').length);
  protected readonly invalidCount = computed(() => this.importRows().filter((r) => r.result === 'invalid').length);

  protected readonly visible = computed(() => filterUsers(this.users(), this.search(), this.roleFilter()));
  private readonly errors = computed(() => validateUser(this.form(), this.mode() === 'edit' ? 'edit' : 'create'));
  protected readonly shown = computed(() => (this.submitted() ? this.errors() : {}) as ReturnType<typeof validateUser>);
  protected readonly passwordError = computed(() => validatePassword(this.newPassword()));
  /** Save buttons are off when the app is offline (TC-ST-ADM-02) or a save runs. */
  protected readonly canSave = computed(() => this.online.online() && !this.busy());

  ngOnInit(): void {
    void this.load();
  }

  protected patch(change: Partial<UserForm>): void {
    this.form.update((f) => ({ ...f, ...change }));
  }

  protected open(mode: Mode, user: AdminUser | null = null): void {
    this.mode.set(mode);
    this.target.set(user);
    this.submitted.set(false);
    this.error.set('');
    this.notice.set('');
    this.newPassword.set('');
    this.importRows.set([]);
    this.form.set(
      user ? { ...EMPTY_USER, fullName: user.fullName, contactNo: user.contactNo ?? '', role: user.role } : EMPTY_USER,
    );
  }

  protected close(): void {
    this.mode.set(null);
  }

  protected async load(): Promise<void> {
    this.loading.set(true);
    try {
      this.users.set(await this.api.listUsers());
    } catch (e) {
      this.error.set(`${this.s.loadFailed} ${errorMessage(e)}`);
    } finally {
      this.loading.set(false);
    }
  }

  /** Runs one server action. On success the form closes. On failure the form values stay. */
  private async run(action: () => Promise<void>, notice: string): Promise<void> {
    if (!this.canSave()) {
      return;
    }
    this.busy.set(true);
    this.error.set('');
    this.notice.set('');
    try {
      await action();
      this.notice.set(notice);
      this.close();
      await this.load();
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }

  protected async save(): Promise<void> {
    this.submitted.set(true);
    if (!this.canSave() || hasErrors(this.errors())) {
      return;
    }
    const f = this.form();
    const common = { fullName: f.fullName.trim(), contactNo: f.contactNo.trim(), role: f.role as AdminRole };
    const user = this.target();
    if (this.mode() === 'edit' && user) {
      await this.run(() => this.api.updateUser(user.id, common), this.s.saved);
    } else {
      await this.run(
        () => this.api.createUser({ ...common, email: f.email.trim(), password: f.password }).then(() => undefined),
        this.t.created,
      );
    }
  }

  /** FR-ADM-05: reads and checks the CSV file. Nothing goes to the server here. */
  protected async pickFile(event: Event): Promise<void> {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    this.error.set('');
    this.notice.set('');
    this.importRows.set([]);
    if (!file) {
      return;
    }
    let parsed;
    try {
      parsed = parseUserImport(await file.text());
    } catch {
      this.error.set(this.imp.readFailed);
      return;
    } finally {
      // The same file can be selected again after a change.
      input.value = '';
    }
    if (!parsed.ok) {
      this.error.set(parsed.error);
      return;
    }
    this.importRows.set(
      parsed.rows.map((r) => ({ ...r, result: r.errors.length > 0 ? 'invalid' : 'ready', reason: '' })),
    );
  }

  /** FR-ADM-05: creates the ready rows one at a time. A failed row does not stop the next rows. */
  protected async runImport(): Promise<void> {
    if (!this.canSave()) {
      return;
    }
    this.busy.set(true);
    this.error.set('');
    this.notice.set('');
    try {
      for (const row of this.importRows()) {
        if (row.result === 'ready') {
          this.setImportResult(row.line, ...(await this.importOne(row)));
        }
      }
      const rows = this.importRows();
      const created = rows.filter((r) => r.result === 'created').length;
      const failed = rows.filter((r) => r.result === 'failed' || r.result === 'not-sent').length;
      this.notice.set(this.imp.done(created, failed));
      await this.load();
    } finally {
      this.busy.set(false);
    }
  }

  private async importOne(row: ImportView): Promise<[ImportResult, string]> {
    if (!this.online.online()) {
      return ['not-sent', ''];
    }
    const f = row.form;
    try {
      await this.api.createUser({ email: f.email, password: f.password, fullName: f.fullName, contactNo: f.contactNo, role: f.role as AdminRole });
      return ['created', ''];
    } catch (e) {
      return ['failed', errorMessage(e)];
    }
  }

  private setImportResult(line: number, result: ImportResult, reason: string): void {
    this.importRows.update((rows) => rows.map((r) => (r.line === line ? { ...r, result, reason } : r)));
  }

  protected resultText(row: ImportView): string {
    const texts: Record<ImportResult, string> = {
      ready: this.imp.ready,
      invalid: '',
      created: this.imp.created,
      failed: this.imp.failed(row.reason),
      'not-sent': this.imp.notSent,
    };
    return texts[row.result];
  }

  protected resultColor(result: ImportResult): string {
    return result === 'created' ? 'success' : result === 'ready' ? 'medium' : 'danger';
  }

  protected async savePassword(): Promise<void> {
    this.submitted.set(true);
    const user = this.target();
    if (!user || !this.canSave() || this.passwordError()) {
      return;
    }
    if (!(await this.confirmResetPassword(user))) {
      return;
    }
    await this.run(() => this.api.resetPassword(user.id, this.newPassword()), this.s.saved);
  }

  protected async toggleActive(user: AdminUser): Promise<void> {
    if (user.status === 'active' && !(await this.confirmDeactivate(user))) {
      return;
    }
    await this.run(() => this.api.setUserActive(user.id, user.status !== 'active'), this.s.saved);
  }

  private async confirmDeactivate(user: AdminUser): Promise<boolean> {
    const alert = await this.alerts.create({
      message: this.t.confirmDeactivate(user.fullName),
      buttons: [
        { text: this.s.cancel, role: 'cancel' },
        { text: this.t.confirm, role: 'destructive' },
      ],
    });
    await alert.present();
    return (await alert.onDidDismiss()).role === 'destructive';
  }

  /** Shows a confirmation before a password reset. Gives true only when the user confirms. */
  private async confirmResetPassword(user: AdminUser): Promise<boolean> {
    const alert = await this.alerts.create({
      header: this.t.resetPassword,
      message: this.t.confirmResetPassword(user.fullName),
      buttons: [
        { text: this.s.cancel, role: 'cancel' },
        { text: this.t.confirm, role: 'confirm' },
      ],
    });
    await alert.present();
    return (await alert.onDidDismiss()).role === 'confirm';
  }
}
