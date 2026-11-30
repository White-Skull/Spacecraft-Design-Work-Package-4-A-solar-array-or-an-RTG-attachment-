import numpy as np


class Bearing:
    def __init__(
        self,
        diameters,
        t,
        width,
        height,
        e_1,
        e_2,
        f_x,
        f_z,
        sigma_max,
        safety_factor=1.5,
    ):
        self.fastener_diameters = np.array(diameters, dtype=float)
        self.n_f = len(self.fastener_diameters)
        if self.n_f < 4 or self.n_f % 2 != 0:
            raise ValueError("Number of fasteners must be even and >= 4")
        self.w = width
        self.h = height
        self.e_1 = e_1
        self.e_2 = e_2
        self.f_x = f_x
        self.f_z = f_z
        self.t = t
        self.sigma_max = sigma_max
        self.sf = safety_factor

    def position_matrix(self):
        max_diameter = np.max(self.fastener_diameters)
        if self.n_f % 2 == 0:
            self.pos_matrix = np.zeros((3, self.n_f))
            for f in range(self.n_f):
                self.pos_matrix[0, f] = ((-1) ** f) * ((self.w - 2 * self.e_2) / 2)
                self.pos_matrix[1, f] = 0
                if 2 * self.e_1 <= max_diameter or 2 * self.e_2 <= max_diameter:
                    raise ValueError("Edge distance too small")

                if f < 2:
                    self.pos_matrix[2, f] = (self.h) / 2 - self.e_1

                elif 2 <= f < 4:
                    self.pos_matrix[2, f] = -((self.h) / 2 - self.e_1)
                else:
                    d_z = (self.h - 2 * self.e_1) / ((self.n_f - 2) / 2)

                    if d_z <= max_diameter:
                        raise ValueError(f"The fastener spacing is not enough.")

                    else:
                        self.pos_matrix[2, f] = ((self.h) / 2 - self.e_1) - int(
                            f / 2 - 1
                        ) * d_z

        return self.pos_matrix

    # print(position_matrix(4, 10, 10, 0.1, 0.1))

    # solving 4.5 using the position matrix
    def determine_cg(self):
        x_row = self.pos_matrix[0, :]
        z_row = self.pos_matrix[2, :]
        x_cg = (np.dot(x_row, self.area)) / (np.sum(self.area))
        z_cg = (np.dot(z_row, self.area)) / (np.sum(self.area))
        y_cg = 0
        self.cg_pos = np.array([x_cg, y_cg, z_cg])
        return self.cg_pos

    # solving 4.6 (calculating the forces that need to be resisted by the fasteners)
    def calculate_forces(self):
        f_cg = np.sqrt((self.f_x**2) + (self.f_z**2))
        f_inplane_x = self.f_x / self.n_f
        f_inplane_z = self.f_z / self.n_f

        moment_y = self.cg_pos[0] * self.f_z - self.f_x * self.cg_pos[2]
        moment = np.array([0, moment_y, 0])

        # determine the position vectors wrt the cg position
        r_matrix = self.pos_matrix - self.cg_pos[:, np.newaxis]

        # determine the cross-product of M and r, this gives us a force in xz plane
        m_cross_r = np.cross(moment, r_matrix, axis=0)  # 3xn

        # then calculate the area moment of inertia
        moment_of_inertia = np.sum((r_matrix**2) * self.area)

        f_inplane_my = (m_cross_r * self.area) / moment_of_inertia

        # based on the applied Fx and Fz determine a matrix to include f_inplanex and f_inplanez
        force_x_z = np.zeros_like(r_matrix)
        force_x_z[0, :] = f_inplane_x
        force_x_z[2, :] = f_inplane_z

        total_forces = f_inplane_my + force_x_z

        self.final_forces = np.zeros(self.n_f)
        for i in range(self.n_f):
            self.final_forces[i] = np.sqrt(
                total_forces[0][i] ** 2
                + total_forces[1][i] ** 2
                + total_forces[2][i] ** 2
            )

        return self.final_forces, f_cg, f_inplane_x, f_inplane_z, f_inplane_my

    def calculate_bearing_stress(self):
        P = self.final_forces
        D = self.fastener_diameters
        self.bearing_stress = P / (D * self.t)
        # using a safety factor of 1.5
        self.margin = (1.5 * self.bearing_stress) / self.sigma_max
        return self.margin

    def analyse(self):
        self.area = (self.fastener_diameters**2) * (np.pi / 4)
        self.position_matrix()  # raises ValueError if fasteners overlap
        self.determine_cg()
        self.calculate_forces()
        return self.calculate_bearing_stress()

    def iterate(self, delta_d=0.0001, max_iter=10_000):
        self.margin = self.analyse()  # initial state

        for it in range(max_iter):
            for el in range(self.n_f):
                if self.margin[el] < 1:
                    self.fastener_diameters[el] = max(
                        self.fastener_diameters[el] - delta_d, delta_d
                    )
                elif self.margin[el] > 1:
                    self.fastener_diameters[el] += delta_d

            self.margin = self.analyse()

            if not np.any(self.margin > 1):  # nothing fails
                break

        else:
            raise RuntimeError("Did not converge within max_iter")

        A_tot = np.pi / 4 * (np.sum(self.fastener_diameters**2))
        return A_tot, self.fastener_diameters


test = Bearing(
    [0.0001] * 6, 0.004, 0.1025, 0.056, 0.03, 0.03, 2295.54, 688.67, 300_000_000
)
A, B = test.iterate()
print(A, B)
